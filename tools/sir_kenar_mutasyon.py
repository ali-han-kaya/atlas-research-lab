#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sir_kenar_mutasyon.py — dort kenar duzeltmesinin 17/17 -> 16/17 kaniti.

NEDEN VAR
  `make sir-mutasyon` tam 20 vakalik selftesti gecici kopyada kosar ve kanit
  JSON'u uretir. Bu hedef daha hizli ve daha dar bir sozlesmeyi her CI
  kosusunda yeniden olcer: push vakalari haric 17 vaka. Dort kenar duzeltmesi
  (merge, rename, ++, shallow kimlik) geri alininca ilgili vaka FAIL vermeli
  (16/17), duzeltme varken 17/17 PASS vermelidir.

  Ana agac yalniz okunur. Her kosu `tempfile.mkdtemp` altinda taze bir kopya
  kurar; mutasyon o kopyada uygulanir ve kopya silinir. Betik basinda ve
  sonunda `git status --porcelain` ayni olmalidir.

KULLANIM
  python3 tools/sir_kenar_mutasyon.py

CIKIS: 0 = taban 17/17 · dort mutasyon 16/17 · ana agac temiz
       1 = sayi, hedef vaka veya agac temizligi uyusmuyor
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sir_kapisi_mutasyon import (  # noqa: E402 - arac ayni dizinden gelir
    VAKALAR,
    _kopya,
    _mutasyon_uygula,
    _ozet,
    _satir,
    _satirlari_ayikla,
    _test_sayisi,
)
from sir_kapisi_selftest import PUSH_VAR  # noqa: E402 - vaka kumesi tek kaynak

SELFTEST = 'tools/sir_kapisi_selftest.py'
BEKLENEN = 20 - len(PUSH_VAR)


def kos(tmp, env):
    r = subprocess.run([sys.executable, str(tmp / SELFTEST), '--kenar'],
                       cwd=str(tmp), env=env, capture_output=True, text=True,
                       timeout=180)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def agac_durumu():
    r = subprocess.run(['git', '-C', str(KOK), 'status', '--porcelain'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('git status okunamadi')
    return r.stdout


def tek_kosu(mutasyon=None):
    tmp = Path(tempfile.mkdtemp(prefix='sir_kenar_'))
    try:
        env = _kopya(tmp)
        if mutasyon:
            _mutasyon_uygula(tmp, mutasyon)
        return kos(tmp, env)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    once = agac_durumu()
    rc0, cikti0 = tek_kosu()
    ozet0 = _ozet(cikti0)
    if rc0 != 0 or _test_sayisi(ozet0) != '%d/%d' % (BEKLENEN, BEKLENEN):
        raise RuntimeError('taban FAIL: rc=%d · %s'
                           % (rc0, ozet0 or cikti0[-400:]))

    for vaka in VAKALAR:
        rc1, cikti1 = tek_kosu(vaka)
        ozet1 = _ozet(cikti1)
        fails = [s for s in _satirlari_ayikla(cikti1) if ' FAIL ' in s]
        fail_satiri = _satir(cikti1, vaka['test'])
        if (rc1 != 1 or _test_sayisi(ozet1) != '%d/%d' % (BEKLENEN - 1, BEKLENEN)
                or len(fails) != 1 or not fail_satiri
                or ' FAIL ' not in fail_satiri):
            raise RuntimeError(
                '%s: beklenen 16/17 FAIL: rc=%d · fail=%d · %s'
                % (vaka['id'], rc1, len(fails), ozet1 or cikti1[-400:]))
        print('  %-9s %-8s 16/17 FAIL · %s'
              % (vaka['id'], vaka['kenar'], fail_satiri))

    sonra = agac_durumu()
    if sonra != once:
        raise RuntimeError('ana agac kirletildi:\n%s' % sonra)
    print('KENAR MUTASYON: PASS — %d/%d kenar · taban 17/17 · '
          'her mutasyon 16/17 FAIL · ana agac temiz'
          % (len(VAKALAR), len(VAKALAR)))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print('FAIL KENAR-MUTASYON: %s' % exc)
        sys.exit(1)
