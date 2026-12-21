#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""yol_cakismasi.py — git agacindaki NFC/casefold yol cakismalarini yakalar.

NEDEN VAR: macOS'un harf ve normalizasyon duyarsiz dosya sistemi, ayni gorunen
ama bayt bayt farkli iki yolu (or. NFC/NFD veya yalniz harf farki) ayni anda
checkout edemez. Case-sensitive bir sistemde ise bu yollar ayri gorunur ve
yanlislikla iki kopya olarak yasayabilir. Bu arac `git ls-tree -r -z
--name-only --full-tree <rev>` ciktisini tarar; her yolu NFC + casefold ile
anahtara cevirir ve ayni anahtara dusen grup(lar)i raporlar.

Kullanim:
  python3 tools/yol_cakismasi.py [--rev HEAD]

CIKIS: 0 = cakisma yok · 1 = cakisma bulundu · 2 = olculemedi (fail-closed)
"""
import argparse
import collections
import subprocess
import sys
import unicodedata


def _anahtar(yol):
    """NFC + casefold anahtari (sir_kapisi R9 ile ayni kural)."""
    return unicodedata.normalize(
        'NFC', unicodedata.normalize('NFC', yol).casefold())


def _gruplar(yollar):
    """Ayni anahtara düşen yollari siralanmis gruplar halinde dondurur."""
    kume = collections.defaultdict(list)
    for yol in sorted(set(yollar)):
        kume[_anahtar(yol)].append(yol)
    return sorted(
        (sorted(grup) for grup in kume.values() if len(grup) > 1),
        key=lambda grup: grup[0])


def tara(rev='HEAD'):
    """git ls-tree ciktisini oku; (yol sayisi, cakisma gruplari) dondur."""
    if not rev or rev.startswith('-'):
        raise ValueError('gecersiz rev: %r' % rev)
    try:
        r = subprocess.run(
            ['git', 'ls-tree', '-r', '-z', '--name-only', '--full-tree', rev],
            capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError('git ls-tree calistirilamadi: %s' % exc)
    if r.returncode != 0:
        hata = r.stderr.decode('utf-8', 'replace').strip()[:300]
        raise RuntimeError('git ls-tree basarisiz (rc=%d): %s'
                           % (r.returncode, hata))
    try:
        yollar = [parca.decode('utf-8') for parca in r.stdout.split(b'\0')
                  if parca]
    except UnicodeDecodeError as exc:
        raise RuntimeError('yol UTF-8 cozulemedi: %s' % exc)
    return len(yollar), _gruplar(yollar)


def main(argv=None):
    p = argparse.ArgumentParser(
        description='git agacindaki NFC/casefold yol cakismalarini yakalar.')
    p.add_argument('--rev', default='HEAD',
                   help='taranacak git rev/tree (varsayilan: HEAD)')
    args = p.parse_args(argv)
    try:
        sayi, cakismalar = tara(args.rev)
    except (OSError, ValueError, RuntimeError) as exc:
        print('YOL-CAKISMASI HATA — %s' % exc, file=sys.stderr)
        return 2
    if not cakismalar:
        print('YOL-CAKISMASI PASS — 0 cakisma · %d yol' % sayi)
        return 0
    print('YOL-CAKISMASI FAIL — %d grup · %d yol'
          % (len(cakismalar), sum(len(grup) for grup in cakismalar)))
    for grup in cakismalar:
        for yol in grup:
            print('  BULGU: %s' % yol)
        print('  ---')
    return 1


if __name__ == '__main__':
    sys.exit(main())
