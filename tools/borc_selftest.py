#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BORC SELFTEST — kanit borcu sicilinin fail-closed davranisini sinar.

Gecici koklerde gercek `tools/borc.py` cagrilir; canli defter ve docs/BORC.md
degistirilmez. Vakalar: temiz uretim, bakiye siniri, suresi gecmis satir,
belge sapmasi, eksik metadata ve gecersiz omur.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ARAC = Path(__file__).resolve().with_name('borc.py')


def _yaz(yol, metin):
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(metin, encoding='utf-8')


def _json_yaz(yol, veri):
    _yaz(yol, json.dumps(veri, ensure_ascii=False, indent=2) + '\n')


def _kayit(eid, durum, borc=None):
    kayit = {
        'id': eid,
        'iddia': '%s test iddiasi' % eid,
        'durum': durum,
        'kaynaklar': [{'dosya': 'docs/KAYNAK.md', 'alinti': 'kaynak'}],
        'gerekce': 'test gerekcesi',
    }
    if borc is not None:
        kayit['borc'] = borc
    return kayit


def _hazirla(kok, kayitlar):
    _json_yaz(kok / 'tools' / 'iddia_defteri.json',
              {'olcum_dosyasi': 'tools/iddia_olcum.json',
               'iddialar': kayitlar,
               'kapsam': {'dahil': []}})


def _calistir(kok, *args):
    komut = [sys.executable, str(ARAC), '--kok', str(kok)] + list(args)
    return subprocess.run(komut, cwd=str(kok), capture_output=True, text=True,
                          timeout=30)


def _cikti(r):
    return (r.stdout or '') + (r.stderr or '')


def main():
    hatalar = []
    toplam = 0

    def bekle(ad, kosul, ayrinti=''):
        nonlocal toplam
        toplam += 1
        if kosul:
            print('PASS  ' + ad)
        else:
            print('FAIL  ' + ad)
            if ayrinti:
                print('      ' + ayrinti.replace('\n', '\n      ')[-1800:])
            hatalar.append(ad)

    temel = [
        _kayit('IDD-01', 'BEYAN',
               {'son_inceleme': '2026-11-20', 'omur_gun': 10}),
        _kayit('IDD-02', 'OLCULMEDI',
               {'son_inceleme': '2026-11-20', 'omur_gun': 10}),
        _kayit('IDD-03', 'AG_GEREKLI',
               {'son_inceleme': '2026-11-20', 'omur_gun': 10}),
        _kayit('IDD-04', 'OLCULDU',
               {'son_inceleme': '2020-01-01', 'omur_gun': 1}),
    ]

    with tempfile.TemporaryDirectory(prefix='borc-selftest-') as gecici:
        kok = Path(gecici) / 'temel'
        _hazirla(kok, temel)

        r = _calistir(kok, '--yaz', '--bugun', '2026-11-20')
        cikti = _cikti(r)
        hedef = kok / 'docs' / 'BORC.md'
        belge = hedef.read_text(encoding='utf-8') if hedef.is_file() else ''
        bekle('temiz sicil yazildi', r.returncode == 0, cikti)
        bekle('sicil uc borc satirini tasir',
              '| IDD-01 | BEYAN |' in belge
              and '| IDD-02 | OLCULMEDI |' in belge
              and '| IDD-03 | AG |' in belge, belge)
        bekle('OLCULDU satiri sicile girmez', 'IDD-04' not in belge, belge)
        bekle('ozet sayaclari dogru',
              '| Borc satiri | 3 |' in belge
              and '| BEYAN | 1 |' in belge
              and '| OLCULMEDI | 1 |' in belge
              and '| AG | 1 |' in belge, belge)

        r = _calistir(kok, '--kontrol', '--bugun', '2026-11-20')
        bekle('temiz sicil kontrolu PASS', r.returncode == 0, _cikti(r))

        # 2026-11-30 sinirdir: o gun gecmis sayilmaz; 1 Aralik kirmizidir.
        r = _calistir(kok, '--kontrol', '--bugun', '2026-11-30')
        bekle('son gecerlilik gunu PASS', r.returncode == 0, _cikti(r))
        r = _calistir(kok, '--kontrol', '--bugun', '2026-12-01')
        cikti = _cikti(r)
        bekle('son gecerlilikten sonraki gun rc=1',
              r.returncode == 1, cikti)
        bekle('suresi gecen satir adlandirilir',
              'GECMIS IDD-01' in cikti and 'IDD-02' in cikti, cikti)

        # Belge sapmasi tek basina kirmizi olmali.
        sapma = Path(gecici) / 'sapma'
        shutil.copytree(kok, sapma)
        with (sapma / 'docs' / 'BORC.md').open('a', encoding='utf-8') as f:
            f.write('\nELLE EKLENMIS SATIR\n')
        r = _calistir(sapma, '--kontrol', '--bugun', '2026-11-20')
        cikti = _cikti(r)
        bekle('belge sapmasi rc=1', r.returncode == 1, cikti)
        bekle('belge sapmasi adlandirilir',
              'docs/BORC.md guncel degil' in cikti, cikti)

        # Eksik metadata sema hatasi (rc=2) olmali; sessizce bos gecmemeli.
        eksik = Path(gecici) / 'eksik'
        shutil.copytree(kok, eksik)
        _hazirla(eksik, [
            _kayit('IDD-01', 'BEYAN',
                   {'son_inceleme': '2026-11-20', 'omur_gun': 10}),
            _kayit('IDD-02', 'OLCULMEDI'),
        ])
        r = _calistir(eksik, '--kontrol', '--bugun', '2026-11-20')
        cikti = _cikti(r)
        bekle('eksik borc metadata rc=2', r.returncode == 2, cikti)
        bekle('eksik metadata adlandirilir',
              'borc metadata yok' in cikti, cikti)

        # Gecersiz omur de sema hatasidir.
        gecersiz = Path(gecici) / 'gecersiz'
        shutil.copytree(kok, gecersiz)
        _hazirla(gecersiz, [
            _kayit('IDD-01', 'BEYAN',
                   {'son_inceleme': '2026-11-20', 'omur_gun': 0}),
        ])
        r = _calistir(gecersiz, '--kontrol', '--bugun', '2026-11-20')
        cikti = _cikti(r)
        bekle('gecersiz omur rc=2', r.returncode == 2, cikti)
        bekle('gecersiz omur adlandirilir',
              'omur_gun pozitif' in cikti, cikti)

    if hatalar:
        print('\nBORC SELFTEST: FAIL — %d/%d' % (len(hatalar), toplam))
        return 1
    print('\nBORC SELFTEST: PASS — %d/%d' % (toplam, toplam))
    return 0


if __name__ == '__main__':
    sys.exit(main())
