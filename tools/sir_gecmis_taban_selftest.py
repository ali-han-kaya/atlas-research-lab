#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sir_gecmis_taban_selftest — tam gecmis tabani ve pre-push onbellegi.

NEDEN VAR
  Taban yalniz sayi tutar; sayi artisi kirmizi olmali, sır degeri hicbir
  ciktiya/JSON'a sizmamali. Pre-push eski commit'leri her seferinde yeniden
  taramamali: taban kapsiyorsa onbellekten okumali. Bu test iki sozlesmeyi
  gecici gercek Git depolarinda olcer; ana agaca yazmaz.

KULLANIM
  python3 tools/sir_gecmis_taban_selftest.py

CIKIS: 0 = butun vakalar gecti · 1 = en az bir vaka kirmizi
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
CANLI = 'postgresql://' + 'kullanici' + ':' + 'gercekparola123' + '@host/db'
SONUCLAR = []


def _kontrol(ad, gecti, ayrinti=''):
    SONUCLAR.append((ad, bool(gecti)))
    print('  %-5s %s%s' % ('PASS' if gecti else 'FAIL', ad,
                           ('' if gecti else ' :: %s' % ayrinti)))


def _git(depo, *args):
    return subprocess.run(['git'] + list(args), cwd=str(depo),
                          capture_output=True, text=True)


def _kos(depo, *args):
    return subprocess.run([sys.executable] + list(args), cwd=str(depo),
                          capture_output=True, text=True)


def _yaz(yol, metin):
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(metin, encoding='utf-8')


def _depo(tmp, ad='depo'):
    depo = tmp / ad
    depo.mkdir(parents=True)
    r = _git(depo, 'init', '-q', '-b', 'main')
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[:120])
    for komut in (['config', 'user.name', 'Oz Test'],
                  ['config', 'user.email', 'oztest@example.invalid']):
        _git(depo, *komut)
    for rel in ('tools/sir_kapisi.py', 'tools/sir_desenleri.py',
                'tools/sir_gecmis.py'):
        _yaz(depo / rel, (KOK / rel).read_text(encoding='utf-8'))
    return depo


def _commit(depo, mesaj):
    _git(depo, 'add', '-A')
    r = _git(depo, 'commit', '-q', '-m', mesaj)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[:120])
    return _git(depo, 'rev-parse', 'HEAD').stdout.strip()


def _gecmis(depo, *args):
    return _kos(depo, 'tools/sir_gecmis.py', *args)


def _json(depo):
    return json.loads((depo / 'tools' / 'sir_gecmis_taban.json')
                      .read_text(encoding='utf-8'))


def vaka_taban(tmp):
    depo = _depo(tmp, 'temiz')
    _yaz(depo / 'a.md', 'temiz\n')
    _commit(depo, 'temiz')
    r = _gecmis(depo, '--yaz')
    cikti = (r.stdout or '') + (r.stderr or '')
    veri = _json(depo) if r.returncode == 0 else {}
    _kontrol('temiz taban yazilir', r.returncode == 0
             and veri.get('toplam') == 0
             and all(n == 0 for n in veri.get('kurallar', {}).values()),
             'rc=%d · %s' % (r.returncode, cikti.strip()[:160]))
    r = _gecmis(depo, '--kontrol')
    cikti = (r.stdout or '') + (r.stderr or '')
    _kontrol('temiz taban kontrolu PASS', r.returncode == 0
             and 'SIR GECMIS: PASS' in cikti,
             'rc=%d · %s' % (r.returncode, cikti.strip()[:160]))


def vaka_artis(tmp):
    depo = _depo(tmp, 'artis')
    _yaz(depo / 'a.md', 'temiz\n')
    _commit(depo, 'temiz')
    if _gecmis(depo, '--yaz').returncode != 0:
        return _kontrol('artis kirmizi', False, 'taban yazilamadi')
    _yaz(depo / 's.md', CANLI + '\n')
    _commit(depo, 'canli')
    r = _gecmis(depo, '--kontrol')
    cikti = (r.stdout or '') + (r.stderr or '')
    _kontrol('sayi artinca kirmizi', r.returncode == 1
             and 'canli-dsn' in cikti and 'FAIL' in cikti,
             'rc=%d · %s' % (r.returncode, cikti.strip()[:160]))
    _kontrol('artista deger sizmaz', 'gercekparola123' not in cikti
             and 'gercekparola123' not in (
                 depo / 'tools' / 'sir_gecmis_taban.json').read_text(
                     encoding='utf-8'))
    r = _gecmis(depo, '--yaz')
    if r.returncode != 0:
        return _kontrol('artis tabana yazilir', False, 'yazilamadi')
    veri = _json(depo)
    _kontrol('artis tabana yazilir', veri.get('kurallar', {}).get(
        'canli-dsn') == 1,
        'kurallar=%s' % str(veri.get('kurallar')))
    r = _gecmis(depo, '--kontrol')
    _kontrol('yazilan taban PASS', r.returncode == 0
             and 'SIR GECMIS: PASS' in (r.stdout or ''),
             'rc=%d · %s' % (r.returncode, (r.stdout or '').strip()[:160]))

    # Bilinen ikili sayilir: yeni gif sessizce gecmez, tabana yazilir.
    (depo / 'resim.gif').write_bytes(b'\x00')
    _commit(depo, 'ikili')
    r = _gecmis(depo, '--kontrol')
    cikti = (r.stdout or '') + (r.stderr or '')
    _kontrol('ikili artisi kirmizi', r.returncode == 1
             and 'ikili-atlandi' in cikti,
             'rc=%d · %s' % (r.returncode, cikti.strip()[:160]))
    _gecmis(depo, '--yaz')
    veri = _json(depo)
    _kontrol('ikili sayisi tabana yazilir',
             veri.get('kurallar', {}).get('ikili-atlandi') == 1,
             'kurallar=%s' % str(veri.get('kurallar')))

    # Annotated tag mesaji da tam gecmise dahildir.
    _git(depo, 'tag', '-a', 'v1', '-m', 'CANLI ' + CANLI)
    r = _gecmis(depo, '--kontrol')
    cikti = (r.stdout or '') + (r.stderr or '')
    _kontrol('tag mesaji artisi kirmizi', r.returncode == 1
             and 'canli-dsn' in cikti,
             'rc=%d · %s' % (r.returncode, cikti.strip()[:160]))
    _gecmis(depo, '--yaz')
    r = _gecmis(depo, '--kontrol')
    _kontrol('tag tabana yazilir', r.returncode == 0,
             'rc=%d · %s' % (r.returncode, (r.stdout or '').strip()[:160]))


def vaka_onbellek(tmp):
    depo = _depo(tmp, 'onbellek')
    _yaz(depo / 'a.md', 'temiz\n')
    base = _commit(depo, 'base')
    _yaz(depo / 'eski.md', CANLI + '\n')
    eski = _commit(depo, 'eski canli')
    if _gecmis(depo, '--yaz').returncode != 0:
        return _kontrol('pre-push taban onbellegi', False,
                        'taban yazilamadi')
    _yaz(depo / 'yeni.md', 'temiz\n')
    _commit(depo, 'yeni temiz')
    r = _kos(depo, 'tools/sir_kapisi.py', '--push', 'HEAD', eski, 'origin')
    cikti = (r.stdout or '') + (r.stderr or '')
    _kontrol('pre-push taban onbellegi', r.returncode == 0
             and 'taban onbellegi' in cikti,
             'rc=%d · %s' % (r.returncode, cikti.strip()[:180]))
    _kontrol('onbellekte deger sizmaz', 'gercekparola123' not in cikti)
    # Taban yalniz base'i kapsar; uzak uc base'den ilerideyse gercek tarama.
    _git(depo, 'checkout', '-q', base)
    if _gecmis(depo, '--yaz').returncode != 0:
        return _kontrol('taban kapsamiyorsa gercek tarama', False,
                        'base tabani yazilamadi')
    _git(depo, 'checkout', '-q', 'main')
    r = _kos(depo, 'tools/sir_kapisi.py', '--push', 'HEAD', eski, 'origin')
    cikti = (r.stdout or '') + (r.stderr or '')
    _kontrol('taban kapsamiyorsa gercek tarama', r.returncode == 0
             and 'taban onbellegi' not in cikti
             and 'canli-dsn' in cikti,
             'rc=%d · %s' % (r.returncode, cikti.strip()[:180]))


def vaka_shallow(tmp):
    kaynak = _depo(tmp, 'kaynak')
    _yaz(kaynak / 'a.md', 'temiz\n')
    _commit(kaynak, 'temiz')
    hedef = tmp / 'shallow'
    r = subprocess.run(['git', 'clone', '-q', '--depth', '1',
                        'file://' + str(kaynak), str(hedef)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return _kontrol('sig klon fail-closed', False, 'klon kurulamadi')
    r = _gecmis(hedef, '--kontrol')
    cikti = (r.stdout or '') + (r.stderr or '')
    _kontrol('sig klon fail-closed', r.returncode == 2
             and 'OLCULEMEDI' in cikti,
             'rc=%d · %s' % (r.returncode, cikti.strip()[:160]))


def vaka_aralik(tmp):
    """--aralik ilk..HEAD tabani yazar, karsilastirir ve artista kirmizi olur."""
    depo = _depo(tmp, 'aralik')
    _yaz(depo / 'a.md', 'temiz\n')
    ilk = _commit(depo, 'ilk')
    _yaz(depo / 'b.md', 'temiz\n')
    _commit(depo, 'ikinci')
    aralik = ilk + '..HEAD'
    r = _gecmis(depo, '--yaz', '--aralik', aralik)
    cikti = (r.stdout or '') + (r.stderr or '')
    _kontrol('aralik tabani yazilir', r.returncode == 0,
             'rc=%d · %s' % (r.returncode, cikti.strip()[:160]))
    r = _gecmis(depo, '--kontrol', '--aralik', aralik)
    cikti = (r.stdout or '') + (r.stderr or '')
    _kontrol('aralik tabani PASS', r.returncode == 0
             and 'SIR GECMIS: PASS' in cikti,
             'rc=%d · %s' % (r.returncode, cikti.strip()[:160]))
    _yaz(depo / 'c.md', CANLI + '\n')
    _commit(depo, 'canli')
    r = _gecmis(depo, '--kontrol', '--aralik', aralik)
    cikti = (r.stdout or '') + (r.stderr or '')
    _kontrol('aralik artisi kirmizi', r.returncode == 1
             and 'canli-dsn' in cikti,
             'rc=%d · %s' % (r.returncode, cikti.strip()[:160]))
    _kontrol('aralikta deger sizmaz', 'gercekparola123' not in cikti
             and 'gercekparola123' not in (
                 depo / 'tools' / 'sir_gecmis_taban.json').read_text(
                     encoding='utf-8'))


def vaka_taban_yok(tmp):
    depo = _depo(tmp, 'yok')
    _yaz(depo / 'a.md', 'temiz\n')
    _commit(depo, 'temiz')
    r = _gecmis(depo, '--kontrol')
    cikti = (r.stdout or '') + (r.stderr or '')
    _kontrol('taban yoksa fail-closed', r.returncode == 2
             and 'OLCULEMEDI' in cikti,
             'rc=%d · %s' % (r.returncode, cikti.strip()[:160]))


def vaka_kablolama():
    """Haftalik is ile Makefile hedefi gercekten --aralik ile bagli mi?"""
    make = (KOK / 'Makefile').read_text(encoding='utf-8')
    m = re.search(r'^sir-gecmis-taban:\n((?:\t.*\n)+)', make, re.MULTILINE)
    blok = m.group(1) if m else ''
    _kontrol('make hedefi --kontrol --aralik kullanir',
             '--kontrol' in blok and '--aralik' in blok,
             blok.strip()[:180])
    _kontrol('make hedefi kok commit araligini hesaplar',
             'git rev-list --max-parents=0 HEAD' in blok,
             blok.strip()[:180])
    yml = (KOK / '.github' / 'workflows' / 'dogrula.yml').read_text(
        encoding='utf-8')
    _kontrol('haftalik is make sir-gecmis-taban cagirir',
             'run: make sir-gecmis-taban' in yml
             and "github.event_name == 'schedule'" in yml,
             'dogrula.yml')


def main():
    print('SIR GECMIS TABANI OZ-TESTI — taban artisi + pre-push onbellegi')
    tmp = Path(tempfile.mkdtemp(prefix='sir_gecmis_taban_'))
    try:
        vaka_taban(tmp)
        vaka_artis(tmp)
        vaka_onbellek(tmp)
        vaka_aralik(tmp)
        vaka_shallow(tmp)
        vaka_taban_yok(tmp)
        vaka_kablolama()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    gecen = sum(1 for _, ok in SONUCLAR if ok)
    toplam = len(SONUCLAR)
    print()
    print('HUKUM: %s — %d/%d gecti' % (
        'PASS' if gecen == toplam else 'FAIL', gecen, toplam))
    return 0 if gecen == toplam else 1


if __name__ == '__main__':
    sys.exit(main())
