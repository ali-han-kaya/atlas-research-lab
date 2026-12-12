#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""iddia_bozma_selftest — iddia zincirine alti sahtecilik saldirisi.

NEDEN VAR
  Kapiyi "gercekten yakaliyor mu" diye sinamanin en dogrudan yolu, gercek
  defteri bozup gercek kapinin kirmizi yandigini gormektir. Bunu main uzerinde
  yapmak TEST commit'leri birakir. Bu arac isi GECICI KLONDA yapar: ana agac
  okunur, klon bozulur, kapi klonda kosar, klon silinir.

  Vakalar (her biri beklenen rc ve iz ile):
    0 TEMIZ TABAN  — klon degismez; tam kosu rc=0 ve HUKUM: PASS vermeli.
                     (--hizli bu agir vakayi atlar.)
    1 HAM SATIR    — IDD-48'in saklanan ham satiri degistirilir; rc=1, IDD-48.
    2 DEFTER ALINTISI — IDD-48'in alintisi kaynakta olmayan metne cevrilir;
                     rc=2, IDD-48.
    3 OZET SAYISI  — docs/IDDIA-OZET.md sayaci bozulur; rc=2, "ozet drift".
                     Ozet tum deftere ait oldugu icin tek IDD-* yoktur.
    4 OLCUM_DOSYASI — defterdeki yol baska dosyaya cevrilir; rc=2,
                     "olcum_dosyasi". Yol da tek IDD-* tasimaz.
    5 BEKLENEN DEGER — IDD-48'in beklenen degeri 999/999 yapilir; rc=1,
                     IDD-48 ve beyan=999/999.
    6 YINELENEN ID — IDD-48 kaydi ikinci kez eklenir; rc=2, "yinelenen id",
                     IDD-48.

  Saldiri vakalari `--sadece IDD-48` ile kosar: kapi butun sema/ozet/kapsam
  kapilarini yine denetler, yalniz pahali komutlari kosmaz. Temiz taban ise
  tam kosudur; "sessiz temiz taban yesil kalsin" iddiasi boyle olculur.

  Her vakadan sonra klon `git checkout -- .` ile geri alinir. Ana agacin
  defterleri ve HEAD'i degismemis olmalidir; bu sozle degil olcumle dogrulanir.

KULLANIM
  python3 tools/iddia_bozma_selftest.py            # temiz taban + alti saldiri
  python3 tools/iddia_bozma_selftest.py --hizli    # yalniz alti saldiri

CIKIS: 0 = temiz taban yesil, alti saldiri beklendigi gibi kirmizi,
        ana agac degismedi · 1 = en az bir beklenti tutmadi
"""
import argparse
import copy
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
HEDEF = 'IDD-48'


def _imza():
    """Ana agacin DOKUNULMAMASI gereken izleri."""
    import hashlib
    defter = _defter_oku(KOK)
    defterler = ('tools/iddia_defteri.json', defter['olcum_dosyasi'])
    iz = {}
    for rel in defterler:
        p = KOK / rel
        iz[rel] = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else '<yok>'
    r = subprocess.run(['git', '-C', str(KOK), 'rev-parse', 'HEAD'],
                       capture_output=True, text=True)
    iz['HEAD'] = r.stdout.strip() if r.returncode == 0 else '<okunamadi>'
    return iz


def _kopya(tmp):
    """Commit'li agacin tek klonu; butun vakalar bu klonda kosar."""
    hedef = tmp / 'depo'
    hedef.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(['git', 'clone', '--quiet', '--no-hardlinks',
                        str(KOK), str(hedef)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('klon kurulamadi: %s'
                           % ((r.stderr or r.stdout).strip()[:200]))
    return hedef


def _geri_al(kopya):
    """Vaka sonrasi klonu commit'li hale dondur."""
    r = subprocess.run(['git', '-C', str(kopya), 'checkout', '--', '.'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('klon geri alinamadi: %s'
                           % ((r.stderr or r.stdout).strip()[:200]))


def _kos(kopya, argumanlar, zaman_asimi):
    basladi = time.time()
    r = subprocess.run([sys.executable, 'tools/iddia.py'] + list(argumanlar),
                       cwd=str(kopya), capture_output=True, text=True,
                       timeout=zaman_asimi)
    return r.returncode, (r.stdout or '') + (r.stderr or ''), time.time() - basladi


def _defter_oku(kok):
    return json.loads((Path(kok) / 'tools' / 'iddia_defteri.json')
                      .read_text(encoding='utf-8'))


def _defter_yaz(kok, veri):
    (Path(kok) / 'tools' / 'iddia_defteri.json').write_text(
        json.dumps(veri, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def _kanit_yolu(kok):
    return Path(kok) / _defter_oku(kok)['olcum_dosyasi']


def _bekle(rc, cikti, beklenen_rc, izler, eid=None):
    """Bir saldiri vaksinin rc ve izlerini denetle."""
    if rc != beklenen_rc:
        return False, 'rc=%d (beklenen %d) · %s' % (
            rc, beklenen_rc, ' '.join(cikti.split())[-300:])
    eksik = [iz for iz in izler if iz not in cikti]
    if eksik:
        return False, 'iz yok: %s · %s' % (
            ', '.join(eksik), ' '.join(cikti.split())[-300:])
    if eid and eid not in cikti:
        return False, 'kirmizi cikti %s adini basmiyor · %s' % (
            eid, ' '.join(cikti.split())[-300:])
    return True, 'rc=%d · %s' % (rc, ' · '.join(izler))


def vaka_temiz_taban(kopya, zaman_asimi):
    """Degismemis klonda tam kosu yesil kalmali."""
    rc, cikti, sure = _kos(kopya, [], zaman_asimi)
    if rc != 0:
        return False, 'rc=%d (beklenen 0) · %s' % (
            rc, ' '.join(cikti.split())[-400:]), sure
    if 'HUKUM: PASS' not in cikti:
        return False, 'HUKUM: PASS yok · %s' % ' '.join(cikti.split())[-400:], sure
    if 'IDDIA FAIL' in cikti:
        return False, 'temiz tabanda IDDIA FAIL var', sure
    return True, 'rc=0 · HUKUM: PASS · temiz taban yesil', sure


def vaka_ham_satir(kopya, zaman_asimi):
    """Saklanan ham satir sahtelenince rc=1 ve IDD-48."""
    yol = _kanit_yolu(kopya)
    veri = json.loads(yol.read_text(encoding='utf-8'))
    if HEDEF not in veri['olcumler']:
        return False, '%s kaydi yok; vaka kurulamadi' % HEDEF, 0.0
    veri['olcumler'][HEDEF]['ham'] = 'LIMIT: 1/1'
    yol.write_text(json.dumps(veri, ensure_ascii=False, indent=2) + '\n',
                   encoding='utf-8')
    rc, cikti, sure = _kos(kopya, ['--sadece', HEDEF], zaman_asimi)
    ok, ayrinti = _bekle(rc, cikti, 1, ['ham kanit beyanla celisiyor'], HEDEF)
    return ok, ayrinti, sure


def vaka_defter_alintisi(kopya, zaman_asimi):
    """Defter alintisi kaynakta yoksa rc=2 ve IDD-48."""
    defter = _defter_oku(kopya)
    kayit = next((k for k in defter['iddialar'] if k['id'] == HEDEF), None)
    if kayit is None or not kayit.get('kaynaklar'):
        return False, '%s kaydi/alintisi yok; vaka kurulamadi' % HEDEF, 0.0
    kayit['kaynaklar'][0]['alinti'] = 'SAHTE ALINTI — KAYNAKTA YOK'
    _defter_yaz(kopya, defter)
    rc, cikti, sure = _kos(kopya, ['--sadece', HEDEF], zaman_asimi)
    ok, ayrinti = _bekle(rc, cikti, 2, ['birebir yok'], HEDEF)
    return ok, ayrinti, sure


def vaka_ozet_sayisi(kopya, zaman_asimi):
    """Ozet sayaci bozulunca rc=2 ve ozet drift."""
    yol = kopya / 'docs' / 'IDDIA-OZET.md'
    metin = yol.read_text(encoding='utf-8')
    yeni, sayi = re.subn(r'olculdu=\d+', 'olculdu=999', metin, count=1)
    if sayi != 1:
        return False, 'ozet blogunda olculdu sayaci yok; vaka kurulamadi', 0.0
    yol.write_text(yeni, encoding='utf-8')
    rc, cikti, sure = _kos(kopya, ['--sadece', HEDEF], zaman_asimi)
    ok, ayrinti = _bekle(rc, cikti, 2, ['ozet drift'])
    return ok, ayrinti, sure


def vaka_olcum_dosyasi(kopya, zaman_asimi):
    """Defterdeki ham kanit yolu degistirilince rc=2."""
    defter = _defter_oku(kopya)
    defter['olcum_dosyasi'] = 'tools/baska.json'
    _defter_yaz(kopya, defter)
    rc, cikti, sure = _kos(kopya, ['--sadece', HEDEF], zaman_asimi)
    ok, ayrinti = _bekle(rc, cikti, 2, ['olcum_dosyasi'])
    return ok, ayrinti, sure


def vaka_beklenen_deger(kopya, zaman_asimi):
    """Beklenen deger sahtelenince rc=1, IDD-48 ve beyan."""
    defter = _defter_oku(kopya)
    kayit = next((k for k in defter['iddialar'] if k['id'] == HEDEF), None)
    if kayit is None:
        return False, '%s kaydi yok; vaka kurulamadi' % HEDEF, 0.0
    kayit['beklenen'] = '999/999'
    _defter_yaz(kopya, defter)
    rc, cikti, sure = _kos(kopya, ['--sadece', HEDEF], zaman_asimi)
    ok, ayrinti = _bekle(rc, cikti, 1, ['beyan=999/999'], HEDEF)
    return ok, ayrinti, sure


def vaka_yinelenen_id(kopya, zaman_asimi):
    """Ayni ID iki kez girilince rc=2 ve IDD-48."""
    defter = _defter_oku(kopya)
    kayit = next((k for k in defter['iddialar'] if k['id'] == HEDEF), None)
    if kayit is None:
        return False, '%s kaydi yok; vaka kurulamadi' % HEDEF, 0.0
    defter['iddialar'].append(copy.deepcopy(kayit))
    _defter_yaz(kopya, defter)
    rc, cikti, sure = _kos(kopya, ['--sadece', HEDEF], zaman_asimi)
    ok, ayrinti = _bekle(rc, cikti, 2, ['yinelenen id'], HEDEF)
    return ok, ayrinti, sure


VAKALAR = (
    ('HAM SATIR (IDD-48)', vaka_ham_satir),
    ('DEFTER ALINTISI (IDD-48)', vaka_defter_alintisi),
    ('OZET SAYISI (global)', vaka_ozet_sayisi),
    ('OLCUM_DOSYASI (global)', vaka_olcum_dosyasi),
    ('BEKLENEN DEGER (IDD-48)', vaka_beklenen_deger),
    ('YINELENEN ID (IDD-48)', vaka_yinelenen_id),
)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--hizli', action='store_true',
                    help='temiz tabanin tam kosusunu atla; alti saldiri kosar')
    a = ap.parse_args(argv)

    once = _imza()
    sonuclar = []
    tmp = Path(tempfile.mkdtemp(prefix='iddia_saldiri_'))
    try:
        print('IDDIA SALDIRI BATARYASI — gecici klonda gercek kapi')
        print('kaynak: %s' % KOK.name)
        print()

        kopya = _kopya(tmp)
        if a.hizli:
            print('  ATLANDI TEMIZ TABAN — tam kosu, --hizli')
        else:
            ok, ayrinti, sure = vaka_temiz_taban(kopya, 1800)
            sonuclar.append(('TEMIZ TABAN', ok))
            print('  %-5s TEMIZ TABAN %.1fs · %s'
                  % ('PASS' if ok else 'FAIL', sure, ayrinti))
            _geri_al(kopya)

        for ad, fonk in VAKALAR:
            try:
                ok, ayrinti, sure = fonk(kopya, 300)
            finally:
                _geri_al(kopya)
            sonuclar.append((ad, ok))
            print('  %-5s %s %.1fs · %s'
                  % ('PASS' if ok else 'FAIL', ad, sure, ayrinti))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    sonra = _imza()
    temiz = (once == sonra)
    print()
    print('  ana agac: %s · HEAD=%s'
          % ('defterler ve gecmis degismedi' if temiz else 'DEGISTI!',
             sonra['HEAD'][:7]))
    if not temiz:
        for anahtar in sorted(set(once) | set(sonra)):
            if once.get(anahtar) != sonra.get(anahtar):
                print('    %s: %s -> %s' % (anahtar, str(once.get(anahtar))[:16],
                                          str(sonra.get(anahtar))[:16]))

    kirik = [ad for ad, ok in sonuclar if not ok]
    print('  vaka=%d · gecen=%d · kalan=%d'
          % (len(sonuclar), len(sonuclar) - len(kirik), len(kirik)))
    if kirik or not temiz:
        print('HUKUM: FAIL — %s'
              % (', '.join(kirik) if kirik else 'ana agac degisti'))
        return 1
    if a.hizli:
        print('HUKUM: PASS (alti saldiri) — temiz taban ATLANDI; '
              'tam kip temiz tabani da olcer.')
    else:
        print('HUKUM: PASS — alti sahtecilik beklendigi gibi kirmizi; '
              'temiz taban yesil.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
