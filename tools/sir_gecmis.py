#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sir_gecmis — ilk commit..HEAD tam gecmisinin kural bazli sır tabani.

NEDEN VAR
  `sir_kapisi --aralik` yalniz sinirli araliklarda ve oz-testlerde kosuyordu.
  Gercek tarihce her commit'iyle taranmadan eski bir sır sessizce kalabilir.
  Bu arac TUM commit'leri tarar, yalniz KURAL SAYILARINI yazar; sır degerini
  ne ekrana ne JSON'a basar.

TABAN
  tools/sir_gecmis_taban.json `ATLAS-SIR-GECMIS/v1` semasindadir: commit,
  ilk_commit, commit_sayisi, kurallar {ad: sayi}, toplam. `--yaz` tabani
  yeniler (elle, bilincli). `--kontrol` sayilari tabanla karsilastirir; bir
  kuralin sayisi artmissa rc=1 verir. Boylece yeni bir sızıntı kirmizi olur.

  Pre-push, tabani onbellek olarak kullanir: uzak uc tabanin commit'inin
  atasi ise eski commit'ler yeniden taranmaz; yalniz yeni commit'ler taranir.

KULLANIM
  python3 tools/sir_gecmis.py --kontrol [--taban <dosya>] [--aralik <ilk>..HEAD]
  python3 tools/sir_gecmis.py --yaz [--taban <dosya>] [--aralik <ilk>..HEAD]

CIKIS: 0 = temiz/artis yok · 1 = kural sayisi artti · 2 = olculemedi
"""
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sir_desenleri import SIR_KALIPLARI  # noqa: E402
from sir_kapisi import (  # noqa: E402
    ATLA_UZANTI,
    TABAN,
    TABAN_SEMA,
    Olculemedi,
    _commit_bulgulari,
    _fikstur,
    _rev_list,
    _taban_oku,
    _tag_bulgulari,
)

KURALLAR = ['canli-dsn', 'neon-token']
for _ad, _kalip in SIR_KALIPLARI:
    if _ad not in ('postgres-dsn', 'neon'):
        KURALLAR.append(_ad)
KURALLAR.append('private-key')
# Bilinen ikili uzantilar metin taranmaz; sayilari da bir "olculmemis" satiri
# olarak tabanda tutulur. Yeni bir pdf/zip/gif sayiyi artirirsa kontrol kirmizi
# olur; sessizce gecmez.
KURALLAR.append('ikili-atlandi')


def _shallow():
    r = subprocess.run(['git', 'rev-parse', '--is-shallow-repository'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise Olculemedi('git rev-parse okunamadi')
    return r.stdout.strip() == 'true'


def _ilk_commit():
    r = subprocess.run(['git', 'rev-list', '--max-parents=0', 'HEAD'],
                       capture_output=True, text=True)
    kokler = r.stdout.split() if r.returncode == 0 else []
    if not kokler:
        raise Olculemedi('ilk commit okunamadi')
    return kokler[-1]


def _atlanan_ikili():
    """Tum tarihteki bilinen ikili uzanti sayisi (yol bazinda tekil)."""
    r = subprocess.run(['git', 'rev-list', '--objects', 'HEAD'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise Olculemedi('nesne listesi okunamadi')
    yollar = set()
    for satir in r.stdout.splitlines():
        parca = satir.split(' ', 1)
        if len(parca) == 2 and os.path.splitext(parca[1])[1] in ATLA_UZANTI:
            yollar.add(parca[1])
    return len(yollar)


def _tag_sha_listesi():
    r = subprocess.run(['git', 'for-each-ref', '--format=%(objectname)',
                        'refs/tags'], capture_output=True, text=True)
    if r.returncode != 0:
        raise Olculemedi('tag listesi okunamadi')
    return r.stdout.split()


def _tara(aralik=None):
    if _shallow():
        raise Olculemedi('sig klon; tam gecmis gerekir')
    shas = _rev_list(aralik or 'HEAD')
    if aralik:
        # `A..HEAD` Git'te A'yi disarida birakir. Ilk commit araligin soluysa
        # onu da tara; aksi halde kok commit'teki sır gorunmez kalir.
        sol = aralik.split('..', 1)[0]
        if sol == _ilk_commit():
            shas = (shas or []) + (_rev_list(sol) or [])
    if not shas:
        raise Olculemedi('aralik okunamadi: %s' % aralik if aralik
                         else 'gecmis okunamadi')
    bulgular, _atlanan = _commit_bulgulari(shas, _fikstur())
    for tag_sha in _tag_sha_listesi():
        bulgular += _tag_bulgulari(tag_sha, _fikstur())
    sayilar = {ad: 0 for ad in KURALLAR}
    for _sha, _yol, _no, kural, _imza in bulgular:
        sayilar[kural] = sayilar.get(kural, 0) + 1
    sayilar['ikili-atlandi'] = _atlanan_ikili()
    return shas, sayilar


def _yaz(yol, veri):
    with open(yol, 'w', encoding='utf-8') as f:
        json.dump(veri, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write('\n')


def _sayilari_bas(sayilar):
    for ad in sorted(sayilar):
        print('  %s=%d' % (ad, sayilar[ad]))


def main(argv):
    yaz = '--yaz' in argv
    if '--kontrol' not in argv and not yaz:
        print('kullanim: --kontrol [--taban <dosya>] [--aralik <ilk>..HEAD] | '
              '--yaz [--taban <dosya>] [--aralik <ilk>..HEAD]')
        return 2
    aralik = None
    if '--aralik' in argv:
        i = argv.index('--aralik')
        if i + 1 >= len(argv):
            print('HATA: --aralik <ilk>..HEAD ister')
            return 2
        aralik = argv[i + 1]
    taban = TABAN
    if '--taban' in argv:
        i = argv.index('--taban')
        if i + 1 >= len(argv):
            print('HATA: --taban <dosya> ister')
            return 2
        taban = argv[i + 1]

    try:
        shas, sayilar = _tara(aralik)
    except Olculemedi as e:
        print('SIR GECMIS OLCULEMEDI — %s' % e)
        return 2
    ilk = _ilk_commit()
    toplam = sum(v for k, v in sayilar.items() if k != 'ikili-atlandi')
    veri = {
        'schema': TABAN_SEMA,
        'commit': shas[0],
        'ilk_commit': ilk,
        'commit_sayisi': len(shas),
        'kurallar': sayilar,
        'toplam': toplam,
    }
    if yaz:
        _yaz(taban, veri)
        print('SIR GECMIS TABAN: yazildi — %d commit · %d bulgu · %s'
              % (len(shas), toplam, taban))
        _sayilari_bas(sayilar)
        return 0

    eski = _taban_oku(taban)
    if eski is None:
        print('SIR GECMIS OLCULEMEDI — taban yok/bozuk: %s' % taban)
        return 2
    _sayilari_bas(sayilar)
    artan = []
    for ad in sorted(set(sayilar) | set(eski['kurallar'])):
        yeni = sayilar.get(ad, 0)
        once = eski['kurallar'].get(ad, 0)
        if yeni > once:
            artan.append((ad, yeni, once))
    if artan:
        for ad, yeni, once in artan:
            print('FAIL %s: %d > taban %d' % (ad, yeni, once))
        print('SIR GECMIS: FAIL — kural sayisi artti · deger BASILMADI')
        return 1
    print('SIR GECMIS: PASS — %d commit · %d bulgu · taban %s'
          % (len(shas), toplam, eski['commit'][:8]))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
