#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sir_kapisi_mutasyon.py — on iki sır kapısı kenarının mutasyon kanıtı.

NEDEN VAR
  Bir düzeltmenin gerçekten bir hatayı kapattığını göstermek için düzeltme
  geçici bir kopyada geri alınır. İlgili selftest vakası FAIL vermeli, düzeltme
  geri konunca aynı vaka PASS vermelidir. Bu betik o ölçümü yapar, sonucu
  `tools/sir_kapisi_mutasyon_kaniti.json` içine yazar ve DEVIR'deki insan-okur
  bölümü aynı kayıttan üretir.

  Kayıt süs değildir: `--kontrol` her koşuda on iki mutasyonu yeniden uygular;
  baseline 37/37'yi ve her mutasyonun beklenen FAIL test sayısını birebir
  arar; kaynak/test SHA-256'larını ve sürümü denetler. CI'da `make
  sir-mutasyon` ile koşar.

HERMETİK ORTAM
  Geçici HOME ve `GIT_CONFIG_GLOBAL` kullanılır; global config'te
  `user.useConfigOnly=true` vardır. Böylece Git, kullanıcı/makine adından
  otomatik kimlik üretemez. `_kimlik(depo)` çağrısı kaldırılan shallow clone
  vakası CI'daki gibi `Author identity unknown` ile FAIL verir; çağrı varken
  PASS verir.

KULLANIM
  python3 tools/sir_kapisi_mutasyon.py --kontrol   # kaydı yeniden ölç ve doğrula
  python3 tools/sir_kapisi_mutasyon.py --yaz       # kaydı ve DEVIR bölümünü yenile

CIKIS: 0 = on iki vaka FAIL->PASS ve kayıt güncel · 1 = kanıt/kayıt uyuşmuyor
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
KANIT = KOK / 'tools' / 'sir_kapisi_mutasyon_kaniti.json'
DEVIR = KOK / 'docs' / 'DEVIR-2026-11-22-1923.md'
SURUM = KOK / 'SURUM.md'
KAPI = 'tools/sir_kapisi.py'
SELFTEST = 'tools/sir_kapisi_selftest.py'
SEMA = 'ATLAS-SIR-MUTASYON/v1'
BASLANGIC = '<!-- SIR_MUTASYON_KANITI:BASLA -->'
BITIS = '<!-- SIR_MUTASYON_KANITI:BITISI -->'
BEKLENEN_TEST = 37
BASLIK = 'SIR KAPISI OZ-TEST:'

# Her vaka: (id, kenar, düzeltme, test adı, mutasyon açıklaması, dosya, eski, yeni)
# `eski` ve `yeni` gerçek kaynak metnidir; biri dosyada tam olarak bir kez
# bulunmazsa betik fail-closed durur. Test adı da selftest kaynağında aranır.
VAKALAR = [
    {
        'id': 'H5-MUT-01',
        'kenar': 'merge',
        'duzeltme': 'git show --first-parent',
        'test': 'merge commit canliyi yakalar',
        'fail_sayisi': 2,  # --aralik vakasi ve gercek pre-push hook vakasi
        'mutasyon': "git show komutundan --first-parent kaldirildi",
        'dosya': KAPI,
        'eski': "['git', 'show', '--first-parent', '--format='",
        'yeni': "['git', 'show', '--format='",
    },
    {
        'id': 'H5-MUT-02',
        'kenar': 'rename',
        'duzeltme': 'staged --diff-filter=ACMRTU -M',
        'test': 'rename staged canliyi yakalar',
        'mutasyon': "staged filtresi ACMRTU -M yerine ACMTU yapildi",
        'dosya': KAPI,
        'eski': "'--diff-filter=ACMRTU', '-M'",
        'yeni': "'--diff-filter=ACMTU'",
    },
    {
        'id': 'H5-MUT-03',
        'kenar': '++ icerik satiri',
        'duzeltme': "+++ yalniz hunk basligi sayilir",
        'test': '++ icerik satiri canliyi yakalar',
        'mutasyon': "+++ ile baslayan eklenmis icerik satiri atlandi",
        'dosya': KAPI,
        'eski': "            if not satir.startswith('+'):\n                continue\n",
        'yeni': ("            if not satir.startswith('+') or "
                 "satir.startswith('+++'):\n                continue\n"),
    },
    {
        'id': 'H5-MUT-04',
        'kenar': 'shallow clone / hermetik git kimligi',
        'duzeltme': 'klonda _kimlik(depo)',
        'test': 'shallow clone yeni siri yakalar',
        'mutasyon': "klonun _kimlik(depo) cagrisi kaldirildi",
        'dosya': SELFTEST,
        'eski': "        _kimlik(depo)\n        _yaz(depo / 'new.md', CANLI + '\\n')",
        'yeni': "        _yaz(depo / 'new.md', CANLI + '\\n')",
    },
    {
        'id': 'H5-MUT-05',
        'kenar': 'git show olculemedi',
        'duzeltme': 'git show rc!=0 -> rc=2',
        'test': 'olculemedi show',
        'mutasyon': "git show rc!=0 durumunda continue edildi",
        'dosya': KAPI,
        'eski': ("        if g.returncode != 0:\n"
                 "            raise Olculemedi('commit okunamadi: %s' % sha[:8])\n"),
        'yeni': ("        if g.returncode != 0:\n"
                 "            continue\n"),
    },
    {
        'id': 'H5-MUT-06',
        'kenar': 'staged git diff olculemedi',
        'duzeltme': 'git diff rc!=0 -> rc=2',
        'test': 'olculemedi diff',
        'mutasyon': "staged git diff rc'si yok sayildi",
        'dosya': KAPI,
        'eski': ("    if r.returncode != 0:\n"
                 "        raise Olculemedi('staged liste okunamadi')\n"),
        'yeni': "",
    },
    {
        'id': 'H5-MUT-07',
        'kenar': 'UTF-8 olculemedi',
        'fail_sayisi': 4,  # UTF-8 + iki OKUNAMADI + karisik atlanan vakasi
        'duzeltme': 'cozulemedi sayimi rc=2',
        'test': 'olculemedi utf8',
        'mutasyon': "UTF-8 cozulemeyen dosya sayimi yok sayildi",
        'dosya': KAPI,
        'eski': ("    if cozulemedi:\n"
                 "        for yol, sebep in cozulemedi:\n"
                 "            print('OKUNAMADI %s · %s' % (yol, sebep))\n"
                 "        print('SIR-KAPISI OLCULEMEDI — %d dosya okunamadi/UTF-8 cozulemedi'\n"
                 "              % len(cozulemedi))\n"
                 "        return 2\n"),
        'yeni': "",
    },
    {
        'id': 'H5-MUT-08',
        'kenar': 'binary push',
        'duzeltme': 'binary diffte yeni blob taranir',
        'test': 'binary push canliyi yakalar',
        'fail_sayisi': 3,
        'mutasyon': "binary diff algisi kaldirildi",
        'dosya': KAPI,
        'eski': ("            if (satir.startswith('Binary files ')\n"
                 "                    or satir.startswith('GIT binary patch')):\n"
                 "                binary = True\n"
                 "                continue\n"),
        'yeni': "",
    },
    {
        'id': 'H5-MUT-09',
        'kenar': 'eski gecmis olculemedi',
        'duzeltme': 'eski gecmis yoksa rc=2',
        'test': 'olculemedi eski',
        'mutasyon': "eski gecmis uyarisi PASS'a dondu",
        'dosya': KAPI,
        'eski': ("    if eski is None:\n"
                 "        print('SIR-KAPISI OLCULEMEDI — eski gecmis taranamadi')\n"
                 "        return 2\n"),
        'yeni': ("    if eski is None:\n"
                 "        print('SIR-KAPISI UYARI: eski gecmis taranamadi · deger BASILMADI')\n"),
    },
    {
        'id': 'H5-MUT-10',
        'kenar': 'tum atlanan sessiz',
        'fail_sayisi': 3,  # atlanan sayisi + staged + karisik vakasi
        'duzeltme': 'atlanan dosya sayisi yazilir',
        'test': 'tum atlanan sayilir',
        'mutasyon': "atlanan dosya raporu kaldirildi",
        'dosya': KAPI,
        'eski': ("    if atlanan:\n"
                 "        for yol, sebep in atlanan:\n"
                 "            print('ATLANDI %s · %s' % (yol, sebep))\n"
                 "        print('SIR-KAPISI: %d dosya taranmadi (ikili uzanti)'\n"
                 "              % len(atlanan))\n"),
        'yeni': "",
    },
    {
        'id': 'H5-MUT-11',
        'kenar': 'commit/tag mesaji',
        'duzeltme': 'mesaj ayni satir ayristiricisiyla taranir',
        'test': 'mesaj canliyi yakalar',
        'mutasyon': "commit mesaji taramasi kaldirildi",
        'dosya': KAPI,
        'eski': ("        mesaj_g = subprocess.run(['git', 'show', '-s', '--format=%B', sha],\n"
                 "                                 capture_output=True)\n"
                 "        if mesaj_g.returncode != 0:\n"
                 "            raise Olculemedi('commit mesaji okunamadi: %s' % sha[:8])\n"
                 "        try:\n"
                 "            mesaj = mesaj_g.stdout.decode('utf-8')\n"
                 "        except UnicodeDecodeError:\n"
                 "            raise Olculemedi('commit mesaji UTF-8 cozulemedi: %s' % sha[:8])\n"
                 "        for _s, _y, no, kural, imza in tara(mesaj, '(commit mesaji)', fikstur):\n"
                 "            bulgular.append((kisa, '(commit mesaji)', no, kural, imza))\n"),
        'yeni': "",
    },
    {
        'id': 'H5-MUT-12',
        'kenar': 'yol cakismasi',
        'duzeltme': 'NFC + casefold yol anahtari',
        'test': 'yol cakismasi commit engeller',
        'mutasyon': "yol anahtari normalize/casefold edilmeden karsilastirildi",
        'dosya': KAPI,
        'eski': ("def _yol_anahtari(yol):\n"
                 "    \"\"\"Casefold + NFC anahtari: harf ve normalizasyon farkini esitler.\"\"\"\n"
                 "    return unicodedata.normalize(\n"
                 "        'NFC', unicodedata.normalize('NFC', yol).casefold())\n"),
        'yeni': ("def _yol_anahtari(yol):\n"
                 "    \"\"\"Casefold + NFC anahtari: harf ve normalizasyon farkini esitler.\"\"\"\n"
                 "    return yol\n"),
    },
]


def oku(yol):
    return yol.read_text(encoding='utf-8')


def yaz(yol, metin):
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(metin, encoding='utf-8')


def sha256(yol):
    return hashlib.sha256(yol.read_bytes()).hexdigest()


def git(*args):
    return subprocess.run(['git', '-C', str(KOK)] + list(args),
                          capture_output=True, text=True)


def git_metin(*args):
    r = git(*args)
    if r.returncode != 0:
        raise RuntimeError('git %s: %s' % (' '.join(args),
                                          (r.stderr or r.stdout).strip()[:200]))
    return r.stdout.strip()


def surum_oku():
    m = re.search(r'^Sürüm:\s*(v\d+\.\d+\.\d+)', oku(SURUM), re.MULTILINE)
    if not m:
        raise RuntimeError('SURUM.md icinde sürüm satiri bulunamadi')
    return m.group(1)


def temiz_kaynak():
    """Test edilen iki dosya commit'li mi? Değilse kayıt yanlış commit'e bağlanır."""
    r = git('status', '--porcelain', '--', KAPI, SELFTEST)
    if r.returncode != 0:
        raise RuntimeError('git status: %s' % (r.stderr or r.stdout).strip()[:200])
    if r.stdout.strip():
        raise RuntimeError('kaynak/test temiz degil; once commit et: %s'
                          % r.stdout.strip())


def _satir(cikti, ad):
    """Belirli test adını taşıyan PASS/FAIL satırını döndürür."""
    for satir in cikti.splitlines():
        if ad in satir and re.search(r'\s(PASS|FAIL)\s', satir):
            return satir.strip()
    return ''


def _ozet(cikti):
    for satir in cikti.splitlines():
        if satir.strip().startswith(BASLIK):
            return satir.strip()
    return ''


def _test_sayisi(satir):
    m = re.search(r'(\d+/\d+)', satir)
    return m.group(1) if m else ''


def _satirlari_ayikla(cikti):
    satirlar = []
    for satir in cikti.splitlines():
        if re.search(r'^\s{2}.+\s+(PASS|FAIL)\s', satir):
            satirlar.append(satir.strip())
    return satirlar


def _kopya(tmp):
    """Yalniz gerekli dosyalari kopyalar; gerçek agaca dokunmaz."""
    (tmp / 'tools').mkdir(parents=True)
    (tmp / '.githooks').mkdir(parents=True)
    (tmp / 'home').mkdir()
    shutil.copy2(KOK / KAPI, tmp / KAPI)
    shutil.copy2(KOK / SELFTEST, tmp / SELFTEST)
    shutil.copy2(KOK / 'tools' / 'sir_desenleri.py',
                 tmp / 'tools' / 'sir_desenleri.py')
    shutil.copy2(KOK / 'tools' / 'yayin_kapisi.py',
                 tmp / 'tools' / 'yayin_kapisi.py')
    for ad in ('pre-commit', 'pre-push', 'commit-msg'):
        shutil.copy2(KOK / '.githooks' / ad, tmp / '.githooks' / ad)
    cfg = tmp / 'home' / '.gitconfig'
    yaz(cfg, '[user]\n\tuseConfigOnly = true\n')
    return dict(os.environ,
                HOME=str(tmp / 'home'),
                GIT_CONFIG_NOSYSTEM='1',
                GIT_CONFIG_GLOBAL=str(cfg))


def _kos(tmp, env):
    r = subprocess.run([sys.executable, str(tmp / SELFTEST)],
                       cwd=str(tmp), env=env, capture_output=True,
                       text=True, timeout=180)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def _mutasyon_uygula(tmp, vaka):
    yol = tmp / vaka['dosya']
    metin = oku(yol)
    adet = metin.count(vaka['eski'])
    if adet != 1:
        raise RuntimeError('%s: mutasyon deseni %d kez gecti (1 bekleniyordu)'
                           % (vaka['dosya'], adet))
    yaz(yol, metin.replace(vaka['eski'], vaka['yeni'], 1))


def _tek_kosu(mutasyon=None):
    tmp = Path(tempfile.mkdtemp(prefix='sir_mut_kanit_'))
    try:
        env = _kopya(tmp)
        if mutasyon:
            _mutasyon_uygula(tmp, mutasyon)
        return _kos(tmp, env)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def olc():
    temiz_kaynak()
    for vaka in VAKALAR:
        if vaka['test'] not in oku(KOK / SELFTEST):
            raise RuntimeError('test adi selftest kaynaginda yok: %s'
                               % vaka['test'])

    rc0, cikti0 = _tek_kosu()
    ozet0 = _ozet(cikti0)
    if rc0 != 0 or _test_sayisi(ozet0) != '%d/%d' % (BEKLENEN_TEST, BEKLENEN_TEST):
        raise RuntimeError('baseline FAIL: rc=%d · %s' % (rc0, ozet0 or cikti0[-400:]))
    satirlar0 = _satirlari_ayikla(cikti0)
    if len(satirlar0) != BEKLENEN_TEST:
        raise RuntimeError('baseline test satiri %d (beklenen %d)'
                           % (len(satirlar0), BEKLENEN_TEST))

    vakalar = []
    for vaka in VAKALAR:
        pass_satiri = _satir(cikti0, vaka['test'])
        if not pass_satiri or ' PASS ' not in pass_satiri:
            raise RuntimeError('%s: baseline PASS satiri yok' % vaka['id'])
        rc1, cikti1 = _tek_kosu(vaka)
        ozet1 = _ozet(cikti1)
        fail_satiri = _satir(cikti1, vaka['test'])
        satirlar1 = _satirlari_ayikla(cikti1)
        fail_sayisi = sum(1 for s in satirlar1 if ' FAIL ' in s)
        beklenen_fail = vaka.get('fail_sayisi', 1)
        if (rc1 != 1 or _test_sayisi(ozet1) != '%d/%d' % (
                BEKLENEN_TEST - beklenen_fail, BEKLENEN_TEST)
                or not fail_satiri or ' FAIL ' not in fail_satiri
                or fail_sayisi != beklenen_fail):
            raise RuntimeError(
                '%s: mutasyon beklenen FAIL vermedi: rc=%d · fail=%s · %s'
                % (vaka['id'], rc1, fail_satiri or '-', ozet1 or cikti1[-400:]))
        vakalar.append({
            'id': vaka['id'],
            'kenar': vaka['kenar'],
            'duzeltme': vaka['duzeltme'],
            'test': vaka['test'],
            'mutasyon': vaka['mutasyon'],
            'fail_rc': rc1,
            'fail_test_sayisi': _test_sayisi(ozet1),
            'fail_satiri': fail_satiri,
            'fail_satirlari': [s for s in satirlar1 if ' FAIL ' in s],
            'pass_rc': rc0,
            'pass_test_sayisi': _test_sayisi(ozet0),
            'pass_satiri': pass_satiri,
        })

    return {
        'schema': SEMA,
        'surum': surum_oku(),
        'kod_commit': git_metin('rev-parse', 'HEAD'),
        'kaynak': KAPI,
        'kaynak_sha256': sha256(KOK / KAPI),
        'selftest': SELFTEST,
        'selftest_sha256': sha256(KOK / SELFTEST),
        'hermetik': {
            'HOME': 'gecici',
            'GIT_CONFIG_NOSYSTEM': '1',
            'GIT_CONFIG_GLOBAL': 'gecici; [user] useConfigOnly=true',
        },
        'komut': 'python3 tools/sir_kapisi_mutasyon.py --kontrol',
        'temel': {
            'komut': 'python3 tools/sir_kapisi_selftest.py',
            'rc': rc0,
            'test_sayisi': _test_sayisi(ozet0),
            'satir': ozet0,
        },
        'vakalar': vakalar,
    }


def _normalize(satir):
    """Geçici git commit hash'i kayıtla karşılaştırmada değişkenlik yaratmasın."""
    return re.sub(r'\b[0-9a-f]{40}\b', '<sha>', satir)


def _karsilastir(kayitli, yeni):
    alanlar = ('surum', 'kaynak', 'kaynak_sha256', 'selftest', 'selftest_sha256',
               'temel')
    for alan in alanlar:
        if kayitli.get(alan) != yeni.get(alan):
            raise RuntimeError('kayit alani farkli: %s' % alan)
    eski = {v['id']: v for v in kayitli.get('vakalar', [])}
    yeni_v = {v['id']: v for v in yeni.get('vakalar', [])}
    if set(eski) != set(yeni_v):
        raise RuntimeError('vaka kimlikleri farkli')
    for vid in sorted(yeni_v):
        for alan in ('kenar', 'duzeltme', 'test', 'mutasyon',
                     'fail_rc', 'fail_test_sayisi', 'pass_rc', 'pass_test_sayisi'):
            if eski[vid].get(alan) != yeni_v[vid].get(alan):
                raise RuntimeError('%s: %s farkli' % (vid, alan))
        if _normalize(eski[vid].get('fail_satiri', '')) != _normalize(
                yeni_v[vid].get('fail_satiri', '')):
            raise RuntimeError('%s: fail_satiri farkli' % vid)
        eski_liste = eski[vid].get('fail_satirlari', [eski[vid].get('fail_satiri', '')])
        yeni_liste = yeni_v[vid].get('fail_satirlari', [yeni_v[vid].get('fail_satiri', '')])
        if ([_normalize(s) for s in eski_liste]
                != [_normalize(s) for s in yeni_liste]):
            raise RuntimeError('%s: fail_satirlari farkli' % vid)
        if eski[vid].get('pass_satiri') != yeni_v[vid].get('pass_satiri'):
            raise RuntimeError('%s: pass_satiri farkli' % vid)
    if kayitli.get('kod_commit') != git_metin('rev-parse', 'HEAD'):
        # Kayit commit'i, kaydin kendisini ekleyen commit'in ebeveynidir.
        if subprocess.run(['git', '-C', str(KOK), 'merge-base', '--is-ancestor',
                           str(kayitli.get('kod_commit')), 'HEAD']).returncode != 0:
            raise RuntimeError('kayitli kod_commit HEAD\'in atasi degil')


def _hucre(metin):
    return str(metin).replace('|', '\\|')


def blok(kayit):
    satirlar = [
        BASLANGIC,
        '## Kalıcı mutasyon kanıtı — %s' % kayit['surum'],
        '',
        'Bu bölüm **elle yazılmaz**. Üreten ve doğrulayan: `%s`. '
        'Makine kaydı: `tools/sir_kapisi_mutasyon_kaniti.json`. '
        'CI adımı: `make sir-mutasyon`.' % kayit['komut'],
        '',
        'Kod commit: `%s` · Kaynak SHA-256: `%s` · Selftest SHA-256: `%s`'
        % (kayit['kod_commit'], kayit['kaynak_sha256'][:16],
           kayit['selftest_sha256'][:16]),
        'Hermetik ortam: `HOME` geçici · `GIT_CONFIG_NOSYSTEM=1` · '
        '`GIT_CONFIG_GLOBAL` geçici · `[user] useConfigOnly=true`.',
        '',
        'Temel: `%s` → `rc=%d` · `%s`'
        % (kayit['temel']['komut'], kayit['temel']['rc'],
           kayit['temel']['satir']),
        '',
        '| # | Kenar | Düzeltme | Test | Mutasyon | FAIL (düzeltme geri alınınca) | PASS (düzeltme varken) |',
        '|---|---|---|---|---|---|---|',
    ]
    for v in kayit['vakalar']:
        satirlar.append(
            '| `%s` | %s | %s | `%s` | %s | `rc=%d · %s`<br>`%s` | `rc=%d · %s`<br>`%s` |'
            % (_hucre(v['id']), _hucre(v['kenar']), _hucre(v['duzeltme']),
               _hucre(v['test']), _hucre(v['mutasyon']),
               v['fail_rc'], _hucre(v['fail_test_sayisi']),
               '<br>'.join(_hucre(s) for s in v.get('fail_satirlari',
                                                     [v['fail_satiri']])),
               v['pass_rc'],
               _hucre(v['pass_test_sayisi']), _hucre(v['pass_satiri'])))
    satirlar += ['', BITIS]
    return '\n'.join(satirlar)


def devir_yaz(kayit):
    metin = oku(DEVIR)
    yeni = blok(kayit)
    if BASLANGIC in metin:
        if metin.count(BASLANGIC) != 1 or metin.count(BITIS) != 1:
            raise RuntimeError('DEVIR mutasyon kaniti isaretleri tekil degil')
        bas = metin.index(BASLANGIC)
        bit = metin.index(BITIS, bas) + len(BITIS)
        metin = metin[:bas] + yeni + metin[bit:]
    else:
        metin = metin.rstrip() + '\n\n' + yeni + '\n'
    yaz(DEVIR, metin)


def devir_kontrol(kayit):
    metin = oku(DEVIR)
    if metin.count(BASLANGIC) != 1 or metin.count(BITIS) != 1:
        raise RuntimeError('DEVIR mutasyon kaniti blogu tekil degil')
    bas = metin.index(BASLANGIC)
    bit = metin.index(BITIS, bas) + len(BITIS)
    if metin[bas:bit] != blok(kayit):
        raise RuntimeError('DEVIR mutasyon kaniti blogu kayittan farkli')


def main(argv=None):
    ap = argparse.ArgumentParser(description='Sir kapisi mutasyon kaniti')
    grup = ap.add_mutually_exclusive_group()
    grup.add_argument('--yaz', action='store_true', help='kaniti ve DEVIR blogunu yenile')
    grup.add_argument('--kontrol', action='store_true', help='kaydi yeniden olc (varsayilan)')
    args = ap.parse_args(argv)
    try:
        if args.yaz:
            kayit = olc()
            yaz(KANIT, json.dumps(kayit, ensure_ascii=False, indent=2) + '\n')
            devir_yaz(kayit)
            print('SIR MUTASYON: YAZILDI %s' % KANIT.relative_to(KOK))
            print('SIR MUTASYON: YAZILDI %s' % DEVIR.relative_to(KOK))
        else:
            if not KANIT.is_file():
                raise RuntimeError('%s yok; once --yaz' % KANIT.relative_to(KOK))
            kayitli = json.loads(oku(KANIT))
            if kayitli.get('schema') != SEMA:
                raise RuntimeError('kanit semasi gecersiz: %s' % kayitli.get('schema'))
            yeni = olc()
            _karsilastir(kayitli, yeni)
            devir_kontrol(kayitli)
            print('SIR MUTASYON: PASS — %d/%d vaka FAIL->PASS · kayit %s · surum %s'
                  % (len(kayitli['vakalar']), len(VAKALAR),
                     kayitli['kod_commit'][:8], kayitli['surum']))
        return 0
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as exc:
        print('FAIL SIR-MUTASYON: %s' % exc)
        return 1


if __name__ == '__main__':
    sys.exit(main())
