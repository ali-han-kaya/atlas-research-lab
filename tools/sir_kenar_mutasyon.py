#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sir_kenar_mutasyon.py — dokuz kenar duzeltmesinin 30/30 -> 29/30 kaniti.

NEDEN VAR
  `make sir-mutasyon` tam 37 vakalik selftesti gecici kopyada kosar ve kanit
  JSON'u uretir. Bu hedef daha hizli ve daha dar bir sozlesmeyi her CI
  kosusunda yeniden olcer: push vakalari haric 30 vaka. Dokuz kenar duzeltmesi
  (merge, rename, ++, shallow kimlik, git show/diff olculemedi, UTF-8 sayimi,
  atlanan sayisi, yol cakismasi) geri alininca hedef vakalar FAIL vermeli,
  duzeltme varken 30/30 PASS vermelidir. Binary blob, eski gecmis ve mesaj
  mutasyonlari push/kanca testlerine bagli oldugu icin tam `make sir-mutasyon`
  setinde kalir.

  Ana agac yalniz okunur. Her kosu `tempfile.mkdtemp` altinda taze bir kopya
  kurar; mutasyon o kopyada uygulanir ve kopya silinir. Betik basinda ve
  sonunda `git status --porcelain` ayni olmalidir.

KULLANIM
  python3 tools/sir_kenar_mutasyon.py

CIKIS: 0 = taban 30/30 · dokuz mutasyon hedef vakayi FAIL eder · ana agac temiz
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

# Push testlerine bagli mutasyonlar (binary blob, eski gecmis) burada kosmaz.
VAKALAR = [v for v in VAKALAR if v['test'] not in PUSH_VAR]

SELFTEST = 'tools/sir_kapisi_selftest.py'
BEKLENEN = 37 - len(PUSH_VAR)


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
        # H5-MUT-07 tum okuma hatalarini, H5-MUT-10 atlanan/okunamayan
        # tum yolunu bozar; ilgili vakalar birlikte duser.
        beklenen_fail = {'H5-MUT-07': 4, 'H5-MUT-10': 3}.get(vaka['id'], 1)
        if (rc1 != 1
                or _test_sayisi(ozet1) != '%d/%d' % (
                    BEKLENEN - beklenen_fail, BEKLENEN)
                or len(fails) != beklenen_fail or not fail_satiri
                or ' FAIL ' not in fail_satiri):
            raise RuntimeError(
                '%s: beklenen %d/%d FAIL: rc=%d · fail=%d · %s'
                % (vaka['id'], BEKLENEN - beklenen_fail, BEKLENEN, rc1,
                   len(fails), ozet1 or cikti1[-400:]))
        print('  %-9s %-8s %d/%d FAIL · %s'
              % (vaka['id'], vaka['kenar'], BEKLENEN - beklenen_fail,
                 BEKLENEN, fail_satiri))

    sonra = agac_durumu()
    if sonra != once:
        raise RuntimeError('ana agac kirletildi:\n%s' % sonra)
    print('KENAR MUTASYON: PASS — %d/%d kenar · taban %d/%d · '
          'her mutasyon hedef vakayi FAIL eder · ana agac temiz'
          % (len(VAKALAR), len(VAKALAR), BEKLENEN, BEKLENEN))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print('FAIL KENAR-MUTASYON: %s' % exc)
        sys.exit(1)
