#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""yol_cakismasi_selftest.py — NFC/casefold yol kapisinin regresyon testi.

Bugun (21.12.2026) bildirilen uc gercek cifti tek bir git agacinda kurar:
  - KOMUT_TOOLKIT_v4/ALLAHAŞKI.md (NFC/NFD)
  - KOMUT_TOOLKIT_v4/yahudikaynaklar/Şekina (...).md (NFC/NFD)
  - KOMUT_TOOLKIT_v4/yahudikaynaklar/Şekina_ (...).pdf (NFC/NFD)
Aracin bu uc cifti (6 yol, 3 grup) yakaladigini, temiz agacta sustugunu,
yalniz harf farkini da yakaladigini, olculemeyen rev ve bozuk UTF-8 yolunda
fail-closed kaldigini ve Make/CI baglantisinin durdugunu olcer.

Kullanim: python3 tools/yol_cakismasi_selftest.py
CIKIS: 0 = 6/6 gecti · 1 = en az bir vaka kirmizi
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
ARAC = KOK / 'tools' / 'yol_cakismasi.py'

# Bugunku (21.12.2026) ozel lab NFC/NFD temizliginden gelen 3 cift.
BUGUNKU_CIFTLER = [
    'KOMUT_TOOLKIT_v4/ALLAHAŞKI.md',
    ('KOMUT_TOOLKIT_v4/yahudikaynaklar/'
     'Şekina (İbr. Shekhinah  שכינה) Kabala’da Tanrı’dan ayrı bir '
     '“tanrıça….md'),
    ("KOMUT_TOOLKIT_v4/yahudikaynaklar/"
     "Şekina_ Kabalistik Gelenekte Tanrı'nın Kadınsı Yüzü Üzerine "
     "Tarihsel ve Akademik Bir Sentez.pdf"),
]


def _git(depo, *args, girdi=None):
    ortam = dict(os.environ, GIT_TERMINAL_PROMPT='0',
                 GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
    r = subprocess.run(['git'] + list(args), cwd=str(depo),
                       input=girdi, capture_output=True, text=True,
                       encoding='utf-8', env=ortam, timeout=120)
    if r.returncode != 0:
        raise RuntimeError('git %s: %s' % (' '.join(args),
                                           (r.stderr or r.stdout).strip()[:200]))
    return r.stdout


def _agac_kur(depo, yollar):
    """Verilen yollari (NFC/NFD/case dahil) gercek bir git agacina koyar."""
    ortam = dict(os.environ, GIT_TERMINAL_PROMPT='0',
                 GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
    subprocess.run(['git', 'init', '-q'], cwd=str(depo), capture_output=True,
                   check=True, env=ortam)
    _git(depo, 'config', 'core.precomposeUnicode', 'false')
    _git(depo, 'config', 'core.ignorecase', 'false')
    blob = _git(depo, 'hash-object', '-w', '--stdin', girdi='x\n').strip()
    for yol in yollar:
        _git(depo, 'update-index', '--add', '--cacheinfo', '100644', blob, yol)
    return _git(depo, 'write-tree').strip()


def _calistir(depo, *args):
    r = subprocess.run([sys.executable, str(ARAC)] + list(args),
                       cwd=str(depo), capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=120)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def _vaka_bugunku_uc_cift(tmp):
    yollar = []
    for nfc in BUGUNKU_CIFTLER:
        nfd = unicodedata.normalize('NFD', nfc)
        if nfd == nfc:
            return 'bugunku cift NFD uretmedi: %r' % nfc
        yollar.extend([nfc, nfd])
    depo = tmp / 'uc_cift'
    depo.mkdir()
    agac = _agac_kur(depo, yollar)
    rc, cikti = _calistir(depo, '--rev', agac)
    if rc != 1 or 'YOL-CAKISMASI FAIL' not in cikti:
        return 'uc cift yakalanmadi: rc=%d · %s' % (rc, cikti.strip()[:200])
    if '3 grup · 6 yol' not in cikti or cikti.count('BULGU:') != 6:
        return 'uc cift sayisi yanlis: %s' % cikti.strip()[:240]
    for yol in yollar:
        if yol not in cikti:
            return 'cikti yolu eksik: %r' % yol
    return None


def _vaka_temiz(tmp):
    depo = tmp / 'temiz'
    depo.mkdir()
    agac = _agac_kur(depo, BUGUNKU_CIFTLER + ['README.md'])
    rc, cikti = _calistir(depo, '--rev', agac)
    if rc != 0 or 'YOL-CAKISMASI PASS' not in cikti:
        return 'temiz agac yanlis kirmizi: rc=%d · %s' % (rc, cikti.strip()[:200])
    if '0 cakisma · 4 yol' not in cikti:
        return 'temiz sayisi yanlis: %s' % cikti.strip()[:200]
    return None


def _vaka_harf(tmp):
    depo = tmp / 'harf'
    depo.mkdir()
    agac = _agac_kur(depo, ['Foo.md', 'foo.md'])
    rc, cikti = _calistir(depo, '--rev', agac)
    if rc != 1 or 'YOL-CAKISMASI FAIL' not in cikti:
        return 'harf cakismasi yakalanmadi: rc=%d · %s' % (rc, cikti.strip()[:200])
    if '1 grup · 2 yol' not in cikti or 'Foo.md' not in cikti or 'foo.md' not in cikti:
        return 'harf cakismasi ciktisi yanlis: %s' % cikti.strip()[:200]
    return None


def _vaka_hata(tmp):
    depo = tmp / 'hata'
    depo.mkdir()
    _agac_kur(depo, ['README.md'])
    rc, cikti = _calistir(depo, '--rev', 'YOK-BOYLE-BIR-REV')
    if rc != 2 or 'YOL-CAKISMASI HATA' not in cikti:
        return 'olculemeyen rev fail-closed degil: rc=%d · %s' % (rc, cikti.strip()[:200])
    return None


def _vaka_utf8_bozuk(tmp):
    depo = tmp / 'utf8'
    depo.mkdir()
    ortam = dict(os.environ, GIT_TERMINAL_PROMPT='0',
                 GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
    r = subprocess.run(['git', 'init', '-q'], cwd=str(depo),
                       capture_output=True, env=ortam)
    if r.returncode != 0:
        return 'git init basarisiz'
    r = subprocess.run(['git', 'hash-object', '-w', '--stdin'],
                       input=b'x\n', cwd=str(depo), capture_output=True,
                       env=ortam)
    if r.returncode != 0:
        return 'blob yazilamadi'
    blob = r.stdout.strip().decode('ascii')
    # POSIX argv fsencode + surrogateescape: ham 0xff bayti korunur.
    r = subprocess.run(['git', 'update-index', '--add', '--cacheinfo',
                        '100644', blob, 'bozuk-\udcff.md'],
                       cwd=str(depo), capture_output=True, env=ortam)
    if r.returncode != 0:
        return 'bozuk UTF-8 fiksturu kurulamadi: %s' % (
            r.stderr.decode('utf-8', 'replace').strip()[:160])
    r = subprocess.run(['git', 'write-tree'], cwd=str(depo),
                       capture_output=True, env=ortam)
    if r.returncode != 0:
        return 'write-tree basarisiz'
    agac = r.stdout.strip().decode('ascii')
    rc, cikti = _calistir(depo, '--rev', agac)
    if rc != 2 or 'YOL-CAKISMASI HATA' not in cikti:
        return 'bozuk UTF-8 fail-closed degil: rc=%d · %s' % (
            rc, cikti.strip()[:200])
    return None


def _vaka_baglanti(tmp):
    makefile = (KOK / 'Makefile').read_text(encoding='utf-8')
    dogrula = [s for s in makefile.splitlines() if s.startswith('dogrula:')]
    if not dogrula or 'yol-cakismasi' not in dogrula[0] \
            or 'yol-cakismasi-selftest' not in dogrula[0]:
        return 'make dogrula on kosulu yol-cakismasi hedeflerini icermiyor'
    if 'tools/yol_cakismasi.py' not in makefile \
            or 'tools/yol_cakismasi_selftest.py' not in makefile:
        return 'Makefile arac/test yollarini icermiyor'
    wf = (KOK / '.github/workflows/dogrula.yml').read_text(encoding='utf-8')
    if 'run: make yol-cakismasi yol-cakismasi-selftest' not in wf:
        return 'CI adimi make yol-cakismasi hedeflerini cagirmiyor'
    return None


def main():
    tmp = Path(tempfile.mkdtemp(prefix='yol_cakismasi_'))
    vakalar = [
        ('bugunku 3 cift (6 yol)', _vaka_bugunku_uc_cift),
        ('temiz agac', _vaka_temiz),
        ('harf/casefold cifti', _vaka_harf),
        ('olculemeyen rev', _vaka_hata),
        ('bozuk UTF-8 yolu', _vaka_utf8_bozuk),
        ('make/CI baglantisi', _vaka_baglanti),
    ]
    gecen = 0
    try:
        for ad, fn in vakalar:
            try:
                hata = fn(tmp)
            except Exception as exc:
                hata = '%s: %s' % (type(exc).__name__, exc)
            if hata is None:
                gecen += 1
                print('  OK   %s' % ad)
            else:
                print('  FAIL %s — %s' % (ad, hata))
        print('YOL-CAKISMASI OZ-TEST: %d/%d gecti' % (gecen, len(vakalar)))
        return 0 if gecen == len(vakalar) else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
