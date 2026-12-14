#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""borc.py — iddia defterindeki kanit borclarini tek sicilde topla.

Kapsam yalnizca BEYAN, OLCULMEDI ve AG_GEREKLI satirlaridir. Her satirin
`borc` alaninda son inceleme tarihi ve inceleme omru bulunur:

  "borc": {"son_inceleme": "2026-11-24", "omur_gun": 90}

`omur_gun` verilmezse varsayilan 90 gundur. Son gecerlilik tarihi
`son_inceleme + omur_gun` olarak hesaplanir; bugun bu tarihten sonra ise satir
suresi gecmis sayilir. `make borc` belgeyi ve bu son tarihleri denetler:
guncel olmayan belge veya suresi gecen tek satir rc=1 ile kirmizidir.

KULLANIM
  python3 tools/borc.py                 # markdown'i ekrana bas
  python3 tools/borc.py --kontrol       # docs/BORC.md guncel mi + omur denetimi
  python3 tools/borc.py --yaz           # docs/BORC.md'yi yeniden uret
  python3 tools/borc.py --bugun 2026-11-27
  python3 tools/borc.py --kok /gecici/kok --bugun 2026-11-27 --kontrol
"""
import datetime
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
DEFTER = Path('tools') / 'iddia_defteri.json'
HEDEF = Path('docs') / 'BORC.md'
DURUMLAR = {'BEYAN': 'BEYAN', 'OLCULMEDI': 'OLCULMEDI',
            'AG_GEREKLI': 'AG'}
VARSAYILAN_OMUR_GUN = 90


class BorcHatasi(Exception):
    pass


def _tarih(deger, yer):
    if not isinstance(deger, str):
        raise BorcHatasi('%s: tarih dize degil' % yer)
    try:
        return datetime.date.fromisoformat(deger)
    except ValueError:
        raise BorcHatasi('%s: gecersiz tarih %r (YYYY-MM-DD bekleniyor)'
                         % (yer, deger))


def yukle(kok=KOK):
    yol = Path(kok) / DEFTER
    try:
        veri = json.loads(yol.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        raise BorcHatasi('%s okunamadi: %s' % (DEFTER, e))
    if not isinstance(veri, dict) or not isinstance(veri.get('iddialar'), list):
        raise BorcHatasi('%s: "iddialar" listesi yok' % DEFTER)
    if not veri['iddialar']:
        raise BorcHatasi('%s: defter bos' % DEFTER)
    return veri


def borclari_sec(defter):
    """Hedef durumlardaki satirlari led degere dok; semayi fail-closed denetle."""
    borclar = []
    for sira, kayit in enumerate(defter['iddialar'], 1):
        yer = 'kayit %d' % sira
        if not isinstance(kayit, dict):
            raise BorcHatasi('%s: nesne degil' % yer)
        eid = kayit.get('id')
        durum = kayit.get('durum')
        if not isinstance(eid, str) or not eid:
            raise BorcHatasi('%s: id yok' % yer)
        if durum not in DURUMLAR:
            continue
        if not kayit.get('iddia') or not kayit.get('gerekce'):
            raise BorcHatasi('%s (%s): iddia/gerekce eksik' % (yer, eid))
        kaynaklar = kayit.get('kaynaklar')
        if not isinstance(kaynaklar, list) or not kaynaklar \
                or not isinstance(kaynaklar[0], dict) \
                or not kaynaklar[0].get('dosya'):
            raise BorcHatasi('%s (%s): ilk kaynak dosyasi yok' % (yer, eid))
        borc = kayit.get('borc')
        if not isinstance(borc, dict):
            raise BorcHatasi('%s (%s): borc metadata yok' % (yer, eid))
        son = _tarih(borc.get('son_inceleme'),
                     '%s (%s).borc.son_inceleme' % (yer, eid))
        omur = borc.get('omur_gun', VARSAYILAN_OMUR_GUN)
        if isinstance(omur, bool) or not isinstance(omur, int) or omur <= 0:
            raise BorcHatasi('%s (%s): omur_gun pozitif tam sayi olmali'
                             % (yer, eid))
        gecerlilik = son + datetime.timedelta(days=omur)
        borclar.append({
            'id': eid,
            'iddia': kayit['iddia'],
            'durum': DURUMLAR[durum],
            'kaynak': kaynaklar[0]['dosya'],
            'gerekce': kayit['gerekce'],
            'son_inceleme': son,
            'omur_gun': omur,
            'son_gecerlilik': gecerlilik,
        })
    if not borclar:
        raise BorcHatasi('defterde BEYAN/OLCULMEDI/AG satiri yok')
    return borclar


def _hucre(deger):
    return str(deger).replace('|', '\\|').replace('\n', ' ')


def markdown(borclar):
    sayim = {etiket: 0 for etiket in DURUMLAR.values()}
    for borc in borclar:
        sayim[borc['durum']] += 1
    out = [
        '# Kanit borcu sicili',
        '',
        'Kaynak: `tools/iddia_defteri.json`; uretici `tools/borc.py` '
        '(uretilmis dosya; elle duzenlenmez).',
        '',
        'Bu sicil yalnizca `BEYAN`, `OLCULMEDI` ve `AG_GEREKLI` satirlarini '
        'gosterir; `OLCULDU` satirlari kanit borcu sayilmaz.',
        '',
        'Her satir icin son inceleme tarihi ve inceleme omru birlikte tutulur. '
        'Son gecerlilik = `son_inceleme + omur_gun`. `make borc` bugunu bu '
        'tarihle karsilastirir; suresi gecen tek satir rc=1 ile kirmizidir.',
        '',
        '| Olcum | Deger |',
        '|---|---|',
        '| Borc satiri | %d |' % len(borclar),
        '| BEYAN | %d |' % sayim['BEYAN'],
        '| OLCULMEDI | %d |' % sayim['OLCULMEDI'],
        '| AG | %d |' % sayim['AG'],
        '',
        '| ID | Durum | Iddia | Ilk kaynak | Gerekce | Son inceleme | '
        'Omur (gun) | Son gecerlilik |',
        '|---|---|---|---|---|---|---|---|',
    ]
    for borc in borclar:
        out.append('| %s | %s | %s | `%s` | %s | %s | %d | %s |'
                   % (_hucre(borc['id']), borc['durum'],
                      _hucre(borc['iddia']), _hucre(borc['kaynak']),
                      _hucre(borc['gerekce']), borc['son_inceleme'].isoformat(),
                      borc['omur_gun'], borc['son_gecerlilik'].isoformat()))
    return '\n'.join(out) + '\n'


def _bugun(deger):
    if deger is None:
        return datetime.date.today()
    return _tarih(deger, '--bugun')


def _kontrol(kok, bugun):
    try:
        borclar = borclari_sec(yukle(kok))
        metin = markdown(borclar)
    except BorcHatasi as e:
        print('BORC: FAIL — %s' % e)
        return 2
    hedef = Path(kok) / HEDEF
    sorunlar = []
    if not hedef.is_file():
        sorunlar.append('docs/BORC.md yok — `make borc-yaz` kosun')
    elif hedef.read_text(encoding='utf-8') != metin:
        sorunlar.append('docs/BORC.md guncel degil — `make borc-yaz`')
    gecen = [b for b in borclar if bugun > b['son_gecerlilik']]
    print('BORC: %d kayit · beyan=%d · olculmedi=%d · ag=%d · suresi gecen=%d'
          % (len(borclar),
             sum(1 for b in borclar if b['durum'] == 'BEYAN'),
             sum(1 for b in borclar if b['durum'] == 'OLCULMEDI'),
             sum(1 for b in borclar if b['durum'] == 'AG'),
             len(gecen)))
    for borc in gecen:
        print('  GECMIS %s (%s): son gecerlilik %s, bugun %s'
              % (borc['id'], borc['durum'], borc['son_gecerlilik'],
                 bugun))
    for sorun in sorunlar:
        print('  ' + sorun)
    if sorunlar or gecen:
        print('BORC: FAIL — %d sorun · %d suresi gecen'
              % (len(sorunlar), len(gecen)))
        return 1
    print('BORC: PASS — %d kayit guncel, suresi gecen yok' % len(borclar))
    return 0


def _yaz(kok, bugun):
    try:
        borclar = borclari_sec(yukle(kok))
        metin = markdown(borclar)
    except BorcHatasi as e:
        print('BORC: FAIL — yazilmadi: %s' % e)
        return 2
    hedef = Path(kok) / HEDEF
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_text(metin, encoding='utf-8')
    print('BORC: yazildi · %s · %d kayit' % (HEDEF, len(borclar)))
    gecen = [b for b in borclar if bugun > b['son_gecerlilik']]
    if gecen:
        for borc in gecen:
            print('  GECMIS %s: son gecerlilik %s'
                  % (borc['id'], borc['son_gecerlilik']))
        print('BORC: FAIL — %d suresi gecen satir var' % len(gecen))
        return 1
    return 0


def main(argv):
    kok = KOK
    bugun_metni = None
    yaz = '--yaz' in argv
    kontrol = '--kontrol' in argv
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == '--kok':
            if i + 1 >= len(argv):
                print('BORC: FAIL — --kok deger ister')
                return 2
            kok = Path(argv[i + 1])
            i += 2
            continue
        if arg == '--bugun':
            if i + 1 >= len(argv):
                print('BORC: FAIL — --bugun deger ister')
                return 2
            bugun_metni = argv[i + 1]
            i += 2
            continue
        if arg in ('--yaz', '--kontrol'):
            i += 1
            continue
        print('BORC: FAIL — bilinmeyen arguman: %s' % arg)
        return 2
    try:
        bugun = _bugun(bugun_metni)
    except BorcHatasi as e:
        print('BORC: FAIL — %s' % e)
        return 2
    if yaz:
        return _yaz(kok, bugun)
    if kontrol:
        return _kontrol(kok, bugun)
    try:
        print(markdown(borclari_sec(yukle(kok))), end='')
        return 0
    except BorcHatasi as e:
        print('BORC: FAIL — %s' % e)
        return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
