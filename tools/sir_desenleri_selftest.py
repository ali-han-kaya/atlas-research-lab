#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sir_desenleri_selftest — "kapılar aynı listeyi kullanıyor" parite testi.

NE ÖLÇER
  1. `sir_kapisi`, `dogrula` ve `yayinla` aynı `SIR_KALIPLARI` ve `ANAHTAR`
     nesnelerini kullanır; pre-commit kapsam kapısı `yayin_kapisi` de aynı
     nesneleri kullanır. Liste yedi kuraldır.
  2. `sir_kapisi` yedi kuralı ve PEM anahtarını `--dosyalar`, `--staged` ve
     `--push` yüzeylerinde yakalar; çıktı sır değerini basmaz.
  3. `sir_kapisi`, CI'nın muaf tuttuğu fikstür dosyasını artık engellemez.

KULLANIM
  python3 tools/sir_desenleri_selftest.py
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
TOOLS = KOK / 'tools'
sys.path.insert(0, str(TOOLS))

import sir_desenleri as ortak  # noqa: E402
import sir_kapisi  # noqa: E402
import dogrula  # noqa: E402
import yayinla  # noqa: E402
import yayin_kapisi  # noqa: E402

MODULLER = (
    ('sir_kapisi', sir_kapisi),
    ('dogrula', dogrula),
    ('yayinla', yayinla),
    ('yayin_kapisi', yayin_kapisi),
)
BEKLENEN_ADLAR = ['postgres-dsn', 'neon', 'openai', 'github', 'aws', 'slack',
                  'google']
SIFIR = '0' * 40
FIKSTUR = 'KOMUT_TOOLKIT_v4/ARACLAR/betikler/v4_selftest.py'
# Değerler parçalı kurulur: bu dosya depoda durur; tek parça yazım kendi
# sır tarayıcımızı yanıltırdı.
PEM = '-----BEGIN RSA ' + 'PRIVATE KEY-----\n' + 'A' * 64
VAKALAR = [
    ('postgres-dsn',
     'postgresql://' + 'kullanici' + ':' + 'sifre123' + '@host/db',
     'canli-dsn'),
    ('postgres-dsn-at',
     'postgresql://' + 'user' + '@' + 'example.com' + ':'
     + 'sifre123' + '@host/db', 'canli-dsn'),
    ('neon', 'npg_' + 'A1b2C3d4E5f6', 'neon-token'),
    ('openai', 'sk-' + 'proj-' + 'A' * 24, 'openai'),
    ('github', 'ghp_' + 'A' * 30, 'github'),
    ('aws', 'AKIA' + 'A' * 16, 'aws'),
    ('slack', 'xoxb-' + 'A' * 10, 'slack'),
    ('google', 'AIza' + 'A' * 35, 'google'),
    ('private-key', PEM, 'private-key'),
]
TUM = '\n'.join(ornek for _ad, ornek, _iz in VAKALAR)


def _kos(komut, cwd):
    return subprocess.run(komut, cwd=str(cwd), capture_output=True, text=True)


def _git(depo, *args):
    return _kos(['git'] + list(args), depo)


def _depo(tmp):
    depo = tmp / 'depo'
    depo.mkdir()
    for komut in (['git', 'init', '-q'],
                  ['git', 'config', 'user.name', 'Oz Test'],
                  ['git', 'config', 'user.email', 'oztest@example.invalid']):
        r = _git(depo, *komut[1:])
        if r.returncode != 0:
            raise RuntimeError((r.stderr or r.stdout).strip()[:120])
    return depo


def _sir_kapisi_ornek(ornek, beklenen):
    tmp = Path(tempfile.mkdtemp(prefix='sir_desen_'))
    try:
        yol = tmp / 'ornek.txt'
        yol.write_text(ornek + '\n', encoding='utf-8')
        r = _kos([sys.executable, str(TOOLS / 'sir_kapisi.py'),
                  '--dosyalar', str(yol)], KOK)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 1:
            return False, 'rc=%d (beklenen 1) · %s' % (r.returncode,
                                                       cikti.strip()[:120])
        if beklenen not in cikti:
            return False, '%s izi yok · %s' % (beklenen, cikti.strip()[:120])
        if ornek in cikti:
            return False, 'SIZINTI: deger ciktida gorundu'
        return True, 'rc=1 · %s' % beklenen
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _staged():
    tmp = Path(tempfile.mkdtemp(prefix='sir_staged_'))
    try:
        depo = _depo(tmp)
        (depo / 'hedef.txt').write_text('temiz\n', encoding='utf-8')
        _git(depo, 'add', 'hedef.txt')
        _git(depo, 'commit', '-q', '-m', 'taban')
        os.symlink('hedef.txt', str(depo / 'ornek.txt'))
        _git(depo, 'add', 'ornek.txt')
        _git(depo, 'commit', '-q', '-m', 'symlink')
        _git(depo, 'rm', '-q', 'ornek.txt')
        (depo / 'ornek.txt').write_text(TUM + '\n', encoding='utf-8')
        _git(depo, 'add', 'ornek.txt')
        r = _kos([sys.executable, str(TOOLS / 'sir_kapisi.py'), '--staged'],
                 depo)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 1:
            return False, 'rc=%d (beklenen 1) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        for ad, _ornek, iz in VAKALAR:
            if iz not in cikti:
                return False, '%s izi yok (%s) · %s' % (ad, iz,
                                                        cikti.strip()[:160])
        for _ad, ornek, _iz in VAKALAR:
            if ornek in cikti:
                return False, 'SIZINTI: deger ciktida gorundu'
        return True, 'rc=1 · %d kural (staged T)' % (len(ortak.SIR_KALIPLARI) + 1)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _push():
    tmp = Path(tempfile.mkdtemp(prefix='sir_push_parite_'))
    try:
        depo = _depo(tmp)
        (depo / 'taban.txt').write_text('taban\n', encoding='utf-8')
        _git(depo, 'add', 'taban.txt')
        _git(depo, 'commit', '-q', '-m', 'taban')
        uzak = tmp / 'uzak.git'
        r = _kos(['git', 'init', '--bare', '-q', str(uzak)], tmp)
        if r.returncode != 0:
            return False, 'uzak: %s' % (r.stderr or r.stdout).strip()[:120]
        _git(depo, 'remote', 'add', 'origin', str(uzak))
        r = _git(depo, 'push', '-q', 'origin', 'HEAD:refs/heads/main')
        if r.returncode != 0:
            return False, 'taban push: %s' % (r.stderr or r.stdout).strip()[:120]
        (depo / 'yeni.txt').write_text(TUM + '\n', encoding='utf-8')
        _git(depo, 'add', 'yeni.txt')
        _git(depo, 'commit', '-q', '-m', 'yeni')
        r = _kos([sys.executable, str(TOOLS / 'sir_kapisi.py'),
                  '--push', 'HEAD', SIFIR, 'origin'], depo)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 1:
            return False, 'rc=%d (beklenen 1) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        for ad, _ornek, iz in VAKALAR:
            if iz not in cikti:
                return False, '%s izi yok (%s) · %s' % (ad, iz,
                                                        cikti.strip()[:160])
        for _ad, ornek, _iz in VAKALAR:
            if ornek in cikti:
                return False, 'SIZINTI: deger ciktida gorundu'
        return True, 'rc=1 · %d kural (push)' % (len(ortak.SIR_KALIPLARI) + 1)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _fikstur_temiz():
    r = _kos([sys.executable, str(TOOLS / 'sir_kapisi.py'),
              '--dosyalar', FIKSTUR], KOK)
    cikti = (r.stdout or '') + (r.stderr or '')
    if r.returncode != 0 or 'SIR-KAPISI PASS' not in cikti:
        return False, 'rc=%d · %s' % (r.returncode, cikti.strip()[:160])
    return True, 'rc=0 · fikstur muaf'


def main():
    hatalar = []
    adlar = [ad for ad, _ in ortak.SIR_KALIPLARI]
    if adlar != BEKLENEN_ADLAR:
        hatalar.append('kural listesi beklenenden farkli: %s' % adlar)
    for mod_ad, mod in MODULLER:
        if mod.SIR_KALIPLARI is not ortak.SIR_KALIPLARI:
            hatalar.append('%s.SIR_KALIPLARI ortak listeyle ayni nesne degil'
                           % mod_ad)
        if mod.ANAHTAR is not ortak.ANAHTAR:
            hatalar.append('%s.ANAHTAR ortak desenle ayni nesne degil'
                           % mod_ad)
        if (hasattr(mod, 'FIKSTUR_DOSYALARI')
                and mod.FIKSTUR_DOSYALARI != sir_kapisi.FIKSTUR_DOSYALARI):
            hatalar.append('%s.FIKSTUR_DOSYALARI farkli' % mod_ad)

    for ad, ornek, beklenen in VAKALAR:
        ok, ayrinti = _sir_kapisi_ornek(ornek, beklenen)
        if not ok:
            hatalar.append('%s: %s' % (ad, ayrinti))

    for ad, fn in (('staged', _staged), ('push', _push),
                   ('fikstur', _fikstur_temiz)):
        ok, ayrinti = fn()
        if not ok:
            hatalar.append('%s: %s' % (ad, ayrinti))

    if hatalar:
        for hata in hatalar:
            print('FAIL %s' % hata)
        print('PARITE: FAIL — %d sorun' % len(hatalar))
        return 1
    print('PARITE: PASS — %d modul · %d kural · PEM · %d ornek · '
          'staged+push (8 kural) · fikstur'
          % (len(MODULLER), len(ortak.SIR_KALIPLARI), len(VAKALAR)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
