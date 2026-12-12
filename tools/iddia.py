#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""iddia.py — public sayisal iddialari kendi kaynagindan yeniden olcer.

NEDEN VAR: README ve docs icindeki sayilar betiklerden gelir, ama betikten
belgeye aktarim elle yapilir; elle aktarilan sayi bayatlayabilir. Bu betik her
iddiayi gectigi dosyadaki BIREBIR cumleye baglar, onu ureten komutu kosar ve
beyan ile olcumu karsilastirir. Tutmayan satir kimligiyle (IDD-07) kirmizi
basilir ve rc=1 doner.

HAM KANIT: her OLCULDU satirinin son olculen ham cikti SATIRI defterdeki
`olcum_dosyasi` alanindan cozulen yolda (tek gecerli deger:
`tools/iddia_olcum.json`) ayni IDD-* anahtariyla saklanir; yol okuma ve
yazmada bu alandan gelir, alan sabit degere kilitlidir.
Varsayilan kosu uc seyi birden ister:
  1. ham kanit satiri guncel komut ciktisinda BIREBIR ayni olmali,
  2. ham kanit kendi desenine uymali ve beyan edilen degeri vermeli,
  3. ham kanitin komutu/rc'si defterdeki satirla ayni olmali.
Kanit bayat veya bozuksa satir kirmizi olur; `--yaz` yeni anlik goruntuyu
uretir. Boylece iddia -> komut -> ham kanit zinciri defterden okunur.

GIRDI HARITASI: her OLCULDU satiri `girdiler` alaninda komutunun okudugu
dosya/dizinleri tasir. `--yaz` bunlarin sha256 ozetini de saklar; bir girdi
olcumden sonra degistiyse tam kosu komutlari kosmadan `GIRDI BAYAT` ile rc=2
doner. Icerik ozeti kullanilir: taze klonda dosya mtime'i checkout zamanidir,
bu yuzden mtime guvenilir bir bayatlik olcusu degildir.

DURUMLAR
  OLCULDU    komut kosar; ham kanit + desen + beklenen deger ucu de tutmali
  AG_GEREKLI ag ister; varsayilan kosuda ATLANIR, --ag ile olculur. --ag'da
  dis servis yoksa satir AG kalir ve exit 2 doner; sahte FAIL uretilmez.
  BEYAN      tarihli/makineye bagli kayit; yeniden kosulmaz, gerekce zorunlu
  OLCULMEDI  bu agacta yeniden uretilemez; gerekce zorunlu

YESILE ZORLAMA YOK: AG_GEREKLI, BEYAN ve OLCULMEDI satirlari PASS sayilmaz;
ozet satirinda ayri ayri sayilir, gerekceleri ve "ham kanit yok" durumu
yaninda basilir.

HIZLI KIP: --hizli, AGIR_BETIKLER'deki (dogrula, mutasyon) komutlari kosmaz;
bu satirlari ATLANDI basar ve PASS saymaz. Girdi ozetleri ucuz oldugu icin
agir satirlarin girdisi --hizli'da da denetlenir. --yaz ile birlesemez (kismi
anlik goruntu tam kaniti silerdi); varsayilan tam kosu aynen kalir.

KAPSAM KAPISI: defter yalniz kendi satirlarini degil kapsamini da denetler.
README.en.md, README.md, README.tr.md, docs/README.md ve docs/EN/QUICKSTART.md
icindeki her sayisal jeton VARSAYILAN-RED altindadir: ya defterdeki bir
alintinin icinde olmali ya da `kapsam.sayisal_istisna` icindeki dar ve gerekceli
bir desenle eslesmelidir. Yalniz kimlik (KANIT-05), surum (v5.5.4), tarih/saat
(2026-11-19), cikis kodu (rc=1), saf tablo hucresi, sira/aralik (1., 1-4) ve
komut secenegi (--limit=1) yapisal olarak muaftir; olcum sozcugu yakinligi
artik jetonu kapsam disina cikaramaz. Kapsanmayan tek bir jeton rc=2 ile
kirmizi olur; hicbir jetonu kapsamayan olu istisna veya uc satirdan genis
istisna da kirmizidir.

CIKIS: 0 = olculen OLCULDU satirlari ham kanitiyla tuttu (--hizli'da agir
       satirlar ATLANDI) · 1 = en az bir iddia tutmadi (veya --yaz sirasinda
       bir satir kirmizi) · 2 = defter/olcum dosyasi bozuk (sema, dosya,
       alinti, eksik/fazla kanit, girdi ozeti), kapsam istisnasi gecersiz,
       kapsanmayan sayisal iddia var, girdi bayat veya hizli kipte
       olculecek satir yok

KULLANIM
  python3 tools/iddia.py                  # agsiz tam dogrulama
  python3 tools/iddia.py --hizli          # dogrula/mutasyon satirlarini atla
  python3 tools/iddia.py --kanit          # her PASS satirinin ham kanitini da bas
  python3 tools/iddia.py --ag             # ag gerektiren satirlari da olc
  python3 tools/iddia.py --sadece IDD-01,IDD-24
  python3 tools/iddia.py --iz IDD-48      # tek iddiayi defterden ham kanita izle
  python3 tools/iddia.py --yaz            # ham kanit anlik goruntusunu yenile
  python3 tools/iddia.py --dokuman        # README/docs make + CI job sozlesmesi
"""
import concurrent.futures
import datetime
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

import kapi_cikti

KOK = Path(__file__).resolve().parents[1]
DEFTER = KOK / 'tools' / 'iddia_defteri.json'
# Defterdeki olcum_dosyasi alaninin kilitli degeri; dosya yolu bu alandan
# cozulur, sabit bir Path'ten okunmaz veya yazilmaz.
OLCUM_KILIDI = 'tools/iddia_olcum.json'
OZET_DOSYASI = KOK / 'docs' / 'IDDIA-OZET.md'
OZET_BASLA = '<!-- IDDIA-OZET:BASLA -->'
OZET_BITIR = '<!-- IDDIA-OZET:BITIR -->'
ZAMAN_ASIMI = 600
DURUMLAR = ('OLCULDU', 'AG_GEREKLI', 'BEYAN', 'OLCULMEDI')
# --hizli bu betikleri kosan satirlari atlar; varsayilan kosu hepsini olcer.
AGIR_BETIKLER = ('tools/dogrula.py', 'tools/mutasyon_bataryasi.py')
# Kapsam kapisi: bir istisna en fazla bu kadar satiri kapsayabilir. Daha genis
# bir desen, kapsami kapali degil acik hale getirir; bu yuzden kirmizidir.
AZAMI_ISTISNA_SATIR = 3

# Sayisal jeton: tarih, saat, binlik ayiracli oran, surum, oran ve sade sayi.
# Harfe yapisik rakamlar (KANIT-05, KFAZ0, P0, UTF-8) jeton degildir.
_AYLAR = (r'Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|'
          r'Kasım|Aralık|January|February|March|April|May|June|July|August|'
          r'September|October|November|December|Agustos|Subat|Mayis|Eylul|'
          r'Kasim|Aralik')
KAPSAM_JETON = re.compile(r"""
    (?<![\w.])
    (?:
        \d{1,2}\s+(?:%s)\s+\d{4}
      | \d{4}-\d{2}-\d{2}
      | \d{1,2}:\d{2}(?::\d{2})?
      | \d{1,3}(?:\.\d{3})+(?:/\d{1,3}(?:\.\d{3})+)?
      | v?\d+(?:\.\d+)+
      | \d+/\d+(?:/\d+)?
      | \d+(?:[.,]\d+)?
    )
    (?!\w)
""" % _AYLAR, re.X)
TARIH_JETON = re.compile(
    r'^(?:\d{1,2}\s+(?:%s)\s+\d{4}|'
    r'\d{4}-\d{2}-\d{2}|'
    r'\d{1,2}:\d{2}(?::\d{2})?)$' % _AYLAR, re.I)


class DefterHatasi(Exception):
    pass


def _metin(yol):
    try:
        return (KOK / yol).read_text(encoding='utf-8')
    except OSError as e:
        raise DefterHatasi('%s okunamadi: %s' % (yol, e))


def ham_kanit_yolu(defter):
    """Defterdeki `olcum_dosyasi` alanini tek kaynak olarak coz.

    Alan `tools/iddia_olcum.json` disina cikamaz; yol yine de alandan
    uretilir. Boylece okuma ve yazma ayni tek kaynagi kullanir.
    """
    rel = defter.get('olcum_dosyasi')
    if rel != OLCUM_KILIDI:
        raise DefterHatasi(
            'sema: olcum_dosyasi %r olmali, bulunan %r'
            % (OLCUM_KILIDI, rel))
    return KOK / rel


def yukle():
    try:
        defter = json.loads(DEFTER.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        raise DefterHatasi('defter okunamadi: %s' % e)
    if not isinstance(defter, dict) or not isinstance(defter.get('iddialar'), list):
        raise DefterHatasi('sema: "iddialar" listesi yok')
    if not defter['iddialar']:
        raise DefterHatasi('sema: defter bos')
    # Ham kanit yolu defterdeki alandan cozulur; alan tek gecerli degere
    # kilitlidir. Boylece iddia -> komut -> ham kanit zinciri defterin
    # kendisinden izlenir.
    ham_kanit_yolu(defter)
    return defter


def _girdi_ozeti(yol):
    """Bir girdi dosyasinin ya da dizinin icerik ozeti (sha256).

    Dosya: ham baytlarin ozeti. Dizin: sirali (goreli yol, dosya ozeti)
    ciftlerinin ozeti; boylece ekleme, silme ve icerik degisimi ayni kapidadir.
    Klon/checkout mtime'i degistirdigi icin mtime karsilastirilmaz.
    """
    tam = KOK / yol
    if tam.is_file():
        return hashlib.sha256(tam.read_bytes()).hexdigest()
    if tam.is_dir():
        ozet = hashlib.sha256()
        for dosya in sorted(tam.rglob('*')):
            if not dosya.is_file():
                continue
            if ('__pycache__' in dosya.parts or dosya.name == '.DS_Store'
                    or dosya.suffix == '.pyc'):
                continue
            rel = dosya.relative_to(tam).as_posix()
            ozet.update(rel.encode('utf-8') + b'\x00')
            ozet.update(hashlib.sha256(dosya.read_bytes()).digest())
        return ozet.hexdigest()
    raise DefterHatasi('girdi yok: %s' % yol)


def _girdileri_denetle(kayit, yer):
    """`girdiler` alanini fail-closed denetle: bos liste ve kok disi yol yok."""
    girdiler = kayit.get('girdiler')
    if not isinstance(girdiler, list) or not girdiler:
        raise DefterHatasi('%s: "girdiler" listesi yok' % yer)
    gorulen = set()
    for girdi in girdiler:
        if not isinstance(girdi, str) or not girdi:
            raise DefterHatasi('%s: girdi yolu dize degil' % yer)
        yol = Path(girdi)
        if yol.is_absolute() or '..' in yol.parts or girdi != yol.as_posix():
            raise DefterHatasi('%s: girdi yolu kok disina cikamaz: %r'
                               % (yer, girdi))
        if girdi in gorulen:
            raise DefterHatasi('%s: yinelenen girdi: %s' % (yer, girdi))
        gorulen.add(girdi)
        tam = KOK / girdi
        if not (tam.is_file() or tam.is_dir()):
            raise DefterHatasi('%s: girdi yok: %s' % (yer, girdi))
    return girdiler


def ozet_satiri(defter):
    """Defterin durum dagilimini belgelenen tek satir biciminde dondur."""
    sayim = {durum: 0 for durum in DURUMLAR}
    for kayit in defter['iddialar']:
        sayim[kayit['durum']] += 1
    return ('olculdu=%d · ag=%d · beyan=%d · olculmedi=%d'
            % (sayim['OLCULDU'], sayim['AG_GEREKLI'],
               sayim['BEYAN'], sayim['OLCULMEDI']))


def ozet_denetle(defter):
    """Belgelenen ozet satiri defterin durum dagilimiyla birebir ayni olmali.
    Ozet otomatik yazilmaz; ayrisma sessiz kayma degil, rc=2 kirmizidir."""
    yol = OZET_DOSYASI.relative_to(KOK)
    try:
        metin = OZET_DOSYASI.read_text(encoding='utf-8')
    except OSError as e:
        raise DefterHatasi('%s okunamadi: %s' % (yol, e))
    if OZET_BASLA not in metin or OZET_BITIR not in metin:
        raise DefterHatasi('%s: %s ... %s blogu yok'
                           % (yol, OZET_BASLA, OZET_BITIR))
    blok = metin.split(OZET_BASLA, 1)[1].split(OZET_BITIR, 1)[0]
    satirlar = [s.strip() for s in blok.splitlines() if s.strip()]
    if len(satirlar) != 1:
        raise DefterHatasi('%s: ozet blogu tek satir olmali (bulunan=%d)'
                           % (yol, len(satirlar)))
    beklenen = ozet_satiri(defter)
    if satirlar[0] != beklenen:
        raise DefterHatasi('%s: ozet drift — belge %r, defter %r'
                           % (yol, satirlar[0], beklenen))
    return beklenen


def denetle(defter):
    """Sema + alinti dogrulamasi. Alinti dosyada birebir yoksa defter bozuktur:
    uydurulmus iddia metni kapiya giremez."""
    kimlikler = set()
    for sira, kayit in enumerate(defter['iddialar'], 1):
        yer = 'kayit %d' % sira
        if not isinstance(kayit, dict):
            raise DefterHatasi('%s: nesne degil' % yer)
        for alan in ('id', 'iddia', 'durum', 'kaynaklar'):
            if alan not in kayit:
                raise DefterHatasi('%s: "%s" alani yok' % (yer, alan))
        eid = kayit['id']
        if not re.match(r'^IDD-\d{2,3}$', str(eid)):
            raise DefterHatasi('%s: gecersiz id: %r' % (yer, eid))
        if eid in kimlikler:
            raise DefterHatasi('%s: yinelenen id: %s' % (yer, eid))
        kimlikler.add(eid)
        if kayit['durum'] not in DURUMLAR:
            raise DefterHatasi('%s (%s): gecersiz durum: %r'
                               % (yer, eid, kayit['durum']))
        kaynaklar = kayit['kaynaklar']
        if not isinstance(kaynaklar, list) or not kaynaklar:
            raise DefterHatasi('%s (%s): kaynak yok' % (yer, eid))
        for kaynak in kaynaklar:
            if not isinstance(kaynak, dict) or not kaynak.get('dosya') \
                    or not kaynak.get('alinti'):
                raise DefterHatasi('%s (%s): kaynak dosya/alinti eksik'
                                   % (yer, eid))
            metin = _metin(kaynak['dosya'])
            if kaynak['alinti'] not in metin:
                raise DefterHatasi(
                    '%s (%s): alinti %s icinde birebir yok: %r'
                    % (yer, eid, kaynak['dosya'], kaynak['alinti'][:70]))
        if kayit['durum'] in ('OLCULDU', 'AG_GEREKLI'):
            _girdileri_denetle(kayit, '%s (%s)' % (yer, eid))
            komut = kayit.get('komut')
            if not (isinstance(komut, list) and komut
                    and all(isinstance(a, str) for a in komut)):
                raise DefterHatasi('%s (%s): komut listesi yok' % (yer, eid))
            kapi = kayit.get('kapi')
            if kapi is not None:
                # Kapı çıktısı sürümlü JSON zarfından okunur; serbest metin
                # deseni kabul edilmez. `alan` varsayılan olarak `deger`dir.
                if not isinstance(kapi, dict) or not isinstance(kapi.get('kontrol'), str) \
                        or not kapi['kontrol']:
                    raise DefterHatasi('%s (%s): kapi.kontrol yok' % (yer, eid))
                if kapi.get('alan') is not None and not isinstance(kapi['alan'], str):
                    raise DefterHatasi('%s (%s): kapi.alan dize degil' % (yer, eid))
            else:
                desen = kayit.get('ayikla')
                if not isinstance(desen, str) or not desen:
                    raise DefterHatasi('%s (%s): ayikla deseni yok' % (yer, eid))
                try:
                    rx = re.compile(desen, re.MULTILINE)
                except re.error as e:
                    raise DefterHatasi('%s (%s): desen bozuk: %s' % (yer, eid, e))
                if rx.groups < 1:
                    raise DefterHatasi('%s (%s): desende yakalama grubu yok'
                                       % (yer, eid))
                maske = kayit.get('ham_maske')
                if maske is not None:
                    if not isinstance(maske, str) or not maske:
                        raise DefterHatasi('%s (%s): ham_maske dize degil'
                                           % (yer, eid))
                    try:
                        re.compile(maske, re.MULTILINE)
                    except re.error as e:
                        raise DefterHatasi('%s (%s): ham_maske bozuk: %s'
                                           % (yer, eid, e))
            if not isinstance(kayit.get('beklenen'), str):
                raise DefterHatasi('%s (%s): beklenen deger yok' % (yer, eid))
        elif not kayit.get('gerekce'):
            raise DefterHatasi('%s (%s): %s icin gerekce zorunlu'
                               % (yer, eid, kayit['durum']))


def _anlamli_desen(desen):
    r"""Istisna deseni en az uc harf tasimali: `.*` ve `\d+` gibi genel
    desenler kapsami sessizce acamaz."""
    sade = re.sub(r'\\.', '', desen)
    sade = re.sub(r'\[[^\]]*\]', '', sade)
    return len(re.findall(r'[A-Za-zÇĞİÖŞÜçğıöşü]', sade)) >= 3


def _olcum_penceresi(satir, bas, son):
    """Jetonun iki yanindaki en fazla uc kelime; uzak bir olcum adi jetonu
    iddia yapmaz."""
    once = satir[:bas].split()[-3:]
    sonra = satir[son:].split()[:3]
    return ' '.join(once + sonra)


def _kimlik_mi(satir, bas, son=None):
    """KANIT-05, FIX-003, OLG-1, OLCUM-01…07 gibi kimlik parcasi mi?
    Tirenden once buyuk harf ya da rakam varsa jeton kimlige aittir; kimlik
    zincirleri (OLCUM-01/02/03/06) ve aralik sonlari da kimliktir."""
    if (bas >= 2 and satir[bas - 1] in '-–—'
            and (satir[bas - 2].isupper() or satir[bas - 2].isdigit())):
        return True
    if bas >= 1 and satir[bas - 1] == '…' and son is not None:
        return bool(re.search(r'[A-Z][A-Z0-9]*-\d+$', satir[:bas - 1]))
    if son is not None:
        return bool(re.search(r'[A-Z][A-Z0-9]*-\d+(?:[/…]\d+)+$',
                              satir[:son]))
    return False


def _surum_mu(satir, bas, jeton):
    """v5.5.4 / 1.7.410 gibi noktali surum mu? Iki bilesenli ciplak ondalik
    (1.5) ancak acik surum baglaminda (Python 3.9, surum 1.5) surum sayilir."""
    if re.match(r'^v\d+(?:\.\d+)+$', jeton, re.I):
        return True
    if re.match(r'^\d+(?:\.\d+){2,}$', jeton):
        return True
    once = satir[max(0, bas - 32):bas]
    return bool(re.search(r'(?:python3?|s[üu]r[üu]m|version|release)'
                          r'[\s`(]*[vV]?\s*$', once, re.I))


def _cikis_kodu_mu(satir, bas, son):
    """rc=1, rc!=0, exit code 2, Exit 1 gibi cikis kodu degeri mi?
    Duz metindeki 'exit code is exactly **1**' ve '2 döner' de bu siniftadir."""
    once = satir[max(0, bas - 80):bas]
    sonra = satir[son:son + 50]
    if re.search(r'(?:rc|exit(?:\s+code)?|kod\w*|çıkış\s*kodu|çikis\s*kodu)'
                 r'\s*(?:[=!]=?|:)?\s*[\*`]*$', once, re.I):
        return True
    m = re.search(r'(?:exit|çıkış|çikis)\s*(?:code|kodu)?\b', once, re.I)
    if m and not re.search(r'[.;]\s', once[m.start():]):
        return True
    if re.search(r'(?:returns?|exits?|döner|doner)\s*[\*`]*$', once, re.I):
        return True
    if re.search(r'^\s*[\*`]*(?:ile|olarak|döner|doner|returns?|exits?)\b',
                 sonra, re.I):
        return True
    if re.search(r"^\s*'[a-zçğıöşü]{1,3}\b", sonra, re.I):
        return True
    if re.search(r'(?:make|gnu make).{0,60}\b(?:as|olarak)\s*[\*`]*$',
                 once, re.I):
        return True
    if re.search(r'diff\s*[\*`]*$', once, re.I):
        return True
    return False


def _tablo_hucre_mi(satir, bas, son):
    """Tabloda yalin sayi hucresi mi? Cikis kodu tablolarinda deger sabittir;
    olcum iddiasi degildir. `52 s` gibi birimli hucre iddia olarak kalir."""
    if '|' not in satir:
        return False
    sol = satir.rfind('|', 0, bas)
    sag = satir.find('|', son)
    if sol == -1 or sag == -1:
        return False
    hucre = satir[sol + 1:sag].strip().strip('*` ')
    return hucre == satir[bas:son]


def _sira_numarasi_mi(satir, bas, son):
    """Markdown madde/shell case numarasi veya 1-4 gibi sira araligi mi?"""
    once = satir[:bas]
    if not once.strip() and satir[son:son + 1] in ('.', ')'):
        return True
    if re.match(r'^#{1,6}\s+$', once) and satir[son:son + 1] == '.':
        return True
    if satir[son:son + 1] in '.):' and (bas == 0 or satir[bas - 1] in ' \t([,;'):
        if satir[son + 1:son + 2].isspace() or son + 1 >= len(satir):
            return True
    if re.match(r'^\d+[-–—]\d+(?:[.)]|\s|$)', satir[bas:]):
        if bas == 0 or satir[bas - 1] in ' \t([,;':
            return True
    return False


def _secenek_mi(satir, bas, son):
    """--limit=1, --depth 1, -n 1, UYGULA=1 gibi komut secenegi mi?"""
    once = satir[max(0, bas - 40):bas]
    return bool(re.search(r'(?:--[\w-]+[= ]|-\w[\w-]*[= ]|'
                          r'[A-Z][A-Z0-9_]*=|fetch-depth:\s*)$', once))


def _iddia_mi(jeton, satir, bas, son):
    """Jeton bir sayisal iddia mi? VARSAYILAN-RED: yalniz kimlik, surum,
    tarih/saat, cikis kodu, saf tablo hucresi, sira/aralik ve komut secenegi
    yapisal olarak muaftir. Kalan her jeton defter alintisi ya da gerekceli
    istisna ister; olcum sozcugu yakinligi artik yetmez."""
    if _kimlik_mi(satir, bas, son) or _surum_mu(satir, bas, jeton) \
            or TARIH_JETON.match(jeton):
        return False
    if _cikis_kodu_mu(satir, bas, son):
        return False
    if _tablo_hucre_mi(satir, bas, son) or _sira_numarasi_mi(satir, bas, son):
        return False
    if _secenek_mi(satir, bas, son):
        return False
    return True


def kapsam_denetle(defter):
    """Public dokumanlardaki her sayisal olcum iddiasini defterin alintilariyla
    ya da gerekceli, dar bir istisnayla eslestir. Eksik varsa hepsini dondur;
    istisna semasi bozuksa DefterHatasi yukselt (fail-closed)."""
    kapsam = defter.get('kapsam') or {}
    dosyalar = kapsam.get('dahil')
    if not (isinstance(dosyalar, list) and dosyalar
            and all(isinstance(d, str) and d for d in dosyalar)):
        raise DefterHatasi('kapsam.dahil: public dokuman listesi yok')
    istisnalar = kapsam.get('sayisal_istisna') or []
    if not isinstance(istisnalar, list):
        raise DefterHatasi('kapsam.sayisal_istisna: liste degil')
    kurallar = []
    for sira, kayit in enumerate(istisnalar, 1):
        yer = 'kapsam.sayisal_istisna[%d]' % sira
        if not isinstance(kayit, dict) or not kayit.get('desen') \
                or not kayit.get('neden'):
            raise DefterHatasi('%s: desen ve neden zorunlu' % yer)
        desen = kayit['desen']
        try:
            rx = re.compile(desen)
        except re.error as e:
            raise DefterHatasi('%s: desen bozuk: %s' % (yer, e))
        if not _anlamli_desen(desen):
            raise DefterHatasi('%s: desen cok genis — en az uc harf tasimali: '
                               '%r' % (yer, desen))
        kurallar.append({'rx': rx, 'desen': desen, 'satirlar': set(),
                         'kullanildi': 0})

    sayisal = kapsanan = istisna = 0
    eksikler = []
    for dosya in dosyalar:
        metin = _metin(dosya)
        kapali = bytearray(len(metin))
        for kayit in defter['iddialar']:
            for kaynak in kayit['kaynaklar']:
                if kaynak['dosya'] != dosya:
                    continue
                alinti = kaynak['alinti']
                bas = metin.find(alinti)
                while bas != -1:
                    kapali[bas:bas + len(alinti)] = b'\x01' * len(alinti)
                    bas = metin.find(alinti, bas + 1)
        ofset = 0
        for satir_no, satir in enumerate(metin.split('\n'), 1):
            for eslesme in KAPSAM_JETON.finditer(satir):
                jeton = eslesme.group(0)
                if not _iddia_mi(jeton, satir, eslesme.start(), eslesme.end()):
                    continue
                sayisal += 1
                bas = ofset + eslesme.start()
                son = ofset + eslesme.end()
                if all(kapali[bas:son]):
                    kapsanan += 1
                    continue
                for kural in kurallar:
                    if kural['rx'].search(satir):
                        kural['satirlar'].add((dosya, satir_no))
                        kural['kullanildi'] += 1
                        istisna += 1
                        break
                else:
                    eksikler.append((dosya, satir_no, jeton, satir.strip()))
            ofset += len(satir) + 1

    for kural in kurallar:
        if len(kural['satirlar']) > AZAMI_ISTISNA_SATIR:
            raise DefterHatasi(
                'kapsam.sayisal_istisna: %r cok genis — %d satiri kapsiyor '
                '(azami %d); kapsami daraltin'
                % (kural['desen'], len(kural['satirlar']),
                   AZAMI_ISTISNA_SATIR))
        if not kural['kullanildi']:
            raise DefterHatasi(
                'kapsam.sayisal_istisna: %r hicbir sayisal iddiayi '
                'kapsamiyor (olu istisna)' % kural['desen'])
    return {'dosyalar': dosyalar, 'sayisal': sayisal, 'kapsanan': kapsanan,
            'istisna': istisna, 'eksikler': eksikler}


def olcum_yukle(kanit_yolu, gerekli=True):
    if not kanit_yolu.is_file():
        if gerekli:
            raise DefterHatasi('%s yok — `make iddia-yaz` ile uretin'
                               % kanit_yolu.relative_to(KOK))
        return {'olcumler': {}}
    try:
        veri = json.loads(kanit_yolu.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        raise DefterHatasi('olcum dosyasi okunamadi: %s' % e)
    if not isinstance(veri, dict) or not isinstance(veri.get('olcumler'), dict):
        raise DefterHatasi('olcum semasi: "olcumler" nesnesi yok')
    zaman = veri.get('zaman')
    if not isinstance(zaman, str) or not re.fullmatch(
            r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', zaman):
        raise DefterHatasi('olcum semasi: "zaman" UTC ISO-8601 degil')
    return veri


def agir_mi(kayit):
    """--hizli kipte kosulmayacak pahali bir komut mu?"""
    return any(a.replace('\\', '/') in AGIR_BETIKLER
               for a in (kayit.get('komut') or []))


def denetle_olcum(defter, olcum, hizli=False):
    """OLCULDU kumesi ile ham kanit kumesi birebir ayni olmali: eksik kanit da
    fazla (bayat) kanit da kabul edilmez. --hizli'da kosulmayan agir satirin
    kaniti zorunlu degildir; varsa semasi yine denetlenir."""
    kayitlar = olcum['olcumler']
    iddialar = {k['id']: k for k in defter['iddialar'] if k['durum'] == 'OLCULDU'}
    tum = {k['id'] for k in defter['iddialar'] if k['durum'] == 'OLCULDU'}
    beklenen = {k['id'] for k in defter['iddialar']
                if k['durum'] == 'OLCULDU' and not (hizli and agir_mi(k))}
    fazla = set(kayitlar) - tum
    if fazla:
        raise DefterHatasi('olcum dosyasinda defterde olmayan kayit: %s'
                           % ', '.join(sorted(fazla)))
    eksik = beklenen - set(kayitlar)
    if eksik:
        raise DefterHatasi('OLCULDU satiri icin ham kanit yok: %s — '
                           '`make iddia-yaz`' % ', '.join(sorted(eksik)))
    harita = olcum.get('girdi_haritasi')
    if not isinstance(harita, dict):
        raise DefterHatasi('olcum semasi: "girdi_haritasi" yok — '
                           '`make iddia-yaz`')
    beklenen_harita = {}
    for kayit in defter['iddialar']:
        if kayit['durum'] != 'OLCULDU':
            continue
        for girdi in kayit['girdiler']:
            beklenen_harita.setdefault(girdi, set()).add(kayit['id'])
    if set(harita) != set(beklenen_harita):
        raise DefterHatasi('girdi_haritasi: dosya kumesi defterle ayni degil — '
                           '`make iddia-yaz`')
    for girdi, idler in harita.items():
        if (not isinstance(idler, list) or len(idler) != len(set(idler))
                or set(idler) != beklenen_harita[girdi]):
            raise DefterHatasi('girdi_haritasi: %s -> %r defterle uyusmuyor'
                               % (girdi, idler))
    for eid, kanit in kayitlar.items():
        if not isinstance(kanit, dict):
            raise DefterHatasi('%s: olcum kaydi nesne degil' % eid)
        for alan in ('komut', 'rc', 'ham', 'deger'):
            if alan not in kanit:
                raise DefterHatasi('%s: olcum kaydinda "%s" yok' % (eid, alan))
        if not isinstance(kanit['ham'], str) or not kanit['ham'].strip():
            raise DefterHatasi('%s: ham kanit bos' % eid)
        if not isinstance(kanit['komut'], list):
            raise DefterHatasi('%s: ham kanit komutu liste degil' % eid)
        kayit = iddialar.get(eid)
        if kayit is None:
            raise DefterHatasi('%s: olcum kaydi OLCULDU satirina bagli degil' % eid)
        ozetler = kanit.get('girdi_sha256')
        if not isinstance(ozetler, dict):
            raise DefterHatasi('%s: girdi_sha256 yok — `make iddia-yaz`' % eid)
        if set(ozetler) != set(kayit['girdiler']):
            raise DefterHatasi(
                '%s: girdi_sha256 anahtarlari defterdeki girdilerle ayni degil'
                % eid)
        for girdi, ozet in ozetler.items():
            if not isinstance(ozet, str) or not re.fullmatch(r'[0-9a-f]{64}', ozet):
                raise DefterHatasi('%s: %s girdi ozeti gecersiz'
                                   % (eid, girdi))


def girdi_bayat(defter, olcum, sadece=None):
    """Olcumden sonra degisen girdileri dondur: (zaman, [(ID, yol, once, sonra)]).

    Hash karsilastirmasi ucuzdur; --hizli kipte komutu kosulmayan agir satirin
    girdisi de denetlenir. AG satirlarinin kalici girdi ozeti yoktur; canli
    kosuda zaten her seferinde olculur.
    """
    sadece = sadece or set()
    kayitlar = {k['id']: k for k in defter['iddialar']}
    bayat = []
    for eid, kanit in (olcum.get('olcumler') or {}).items():
        kayit = kayitlar.get(eid)
        if kayit is None or kayit['durum'] != 'OLCULDU':
            continue
        if sadece and eid not in sadece:
            continue
        for girdi in kayit['girdiler']:
            once = kanit['girdi_sha256'][girdi]
            simdi = _girdi_ozeti(girdi)
            if once != simdi:
                bayat.append((eid, girdi, once, simdi))
    return olcum.get('zaman', '?'), bayat


def bayat_yaz(zaman, bayat):
    """Bayat girdi hukmunu satir satir bas; hicbir olcum PASS sayilmaz."""
    satir = len({b[0] for b in bayat})
    print('GIRDI BAYAT — %d satir, %d girdi olcumden sonra degisti '
          '(olcum %s):' % (satir, len(bayat), zaman))
    for eid, girdi, once, simdi in bayat:
        print('  %s · %s · %s -> %s'
              % (eid, girdi, once[:12], simdi[:12]))
    print('  Cozum: `make iddia-yaz` ham kaniti ve girdi ozetlerini yeniler.')
    print('HUKUM: BAYAT — tam kosu baslamadi; hicbir iddia PASS sayilmadi')


def _komut_calistir(argv):
    """(rc, birlesik_metin, stdout) — kapı zarfı YALNIZ stdout'tan okunur.

    Birlesik metin eski `ayikla` desenleri icin korunur; serbest metin
    ayrıştırması uyari satirlarini da gorurdu. JSON zarfi ise stderr'e karisan
    herhangi bir uyariyla bozulmamalidir (CI'da Python 3.12 bunu gosterdi).
    """
    gercek = [sys.executable if a == '{py}' else a for a in argv]
    try:
        sonuc = subprocess.run(gercek, cwd=str(KOK), capture_output=True,
                               text=True, timeout=ZAMAN_ASIMI)
        stdout = sonuc.stdout or ''
        return (sonuc.returncode, stdout + (sonuc.stderr or ''), stdout)
    except subprocess.TimeoutExpired:
        return (124, 'ZAMAN ASIMI (%d s)' % ZAMAN_ASIMI, '')
    except OSError as e:
        return (125, 'KOSULAMADI: %s' % e, '')


def komut_kos(argv, onbellek):
    anahtar = tuple(argv)
    if anahtar in onbellek:
        return onbellek[anahtar]
    kayit = _komut_calistir(argv)
    onbellek[anahtar] = kayit
    return kayit


def _tekil_komutlar(defter, sadece, ag, yaz, hizli=False):
    """Ayni olcum komutunu bir kez kos; defter sirasini koru."""
    komutlar = []
    gorulen = set()
    for kayit in defter['iddialar']:
        if sadece and kayit['id'] not in sadece:
            continue
        durum = kayit['durum']
        if hizli and durum == 'OLCULDU' and agir_mi(kayit):
            continue
        if durum == 'OLCULDU' or (durum == 'AG_GEREKLI' and ag and not yaz):
            anahtar = tuple(kayit['komut'])
            if anahtar not in gorulen:
                gorulen.add(anahtar)
                komutlar.append(anahtar)
    return komutlar


def _paralel_olc(komutlar, onbellek):
    """Bagimsiz olcumleri paralel kos; cikti sirasi defter sirasinda kalir."""
    if not komutlar:
        return
    with concurrent.futures.ThreadPoolExecutor(
            max_workers=min(4, len(komutlar))) as havuz:
        gelecekler = {anahtar: havuz.submit(_komut_calistir, list(anahtar))
                      for anahtar in komutlar}
        for anahtar, gelecek in gelecekler.items():
            onbellek[anahtar] = gelecek.result()


HAM_DEGISKEN = re.compile(r'\b(commit|tree)=[0-9a-f]{7,64}\b')


def ham_normalize(satir):
    """Ham kanit satirini karsilastirma icin normalize et.

    Yalniz DEGISKEN provenance kismi (commit/tree hash) mesru olarak her
    commit'te degisir; onun disinda satir BIREBIR ayni olmalidir. Normalizasyon
    dar tutulur: baska hicbir alan esnetilmez.
    """
    return HAM_DEGISKEN.sub(r'\1=<SHA>', satir)


def _taze_kapi(kayit, onbellek):
    """Sürümlü kapı zarfından tek kontrol değeri seç."""
    rc, _birlesik, cikti = komut_kos(kayit['komut'], onbellek)
    try:
        veri = kapi_cikti.oku(cikti)
        kid = kayit['kapi']['kontrol']
        alan = kayit['kapi'].get('alan') or 'deger'
        deger = str(kapi_cikti.sec(veri, kid, alan))
        kontrol = next(k for k in veri['kontroller'] if k['id'] == kid)
    except (kapi_cikti.SozlesmeHatasi, StopIteration) as e:
        son = cikti.strip().splitlines()[-1] if cikti.strip() else ''
        ayrinti = 'kapi sozlesmesi okunamadi (rc=%d): %s' % (rc, e)
        if son:
            ayrinti += ' · ' + son[:160]
        return False, '-', ayrinti, '', rc
    ham = kontrol.get('ham')
    if not isinstance(ham, str) or not ham.strip():
        return False, deger, 'kapi kontrolunde ham kanit yok', '', rc
    beklenen_rc = int(kayit.get('rc_beklenen', 0))
    if rc != beklenen_rc:
        return False, deger, 'rc=%d (beklenen %d)' % (rc, beklenen_rc), ham, rc
    if kontrol.get('durum') != 'PASS':
        return False, deger, ('kapi kontrol durumu %s'
                              % kontrol.get('durum')), ham, rc
    if deger != kayit['beklenen']:
        return False, deger, ('beyan %s, olcum %s'
                              % (kayit['beklenen'], deger)), ham, rc
    return True, deger, '', ham, rc


def taze(kayit, onbellek):
    """(gecti, deger, ayrinti, ham_satir, rc) — komut + desen/zarf + beklenen."""
    if kayit.get('kapi'):
        return _taze_kapi(kayit, onbellek)
    rc, cikti, _stdout = komut_kos(kayit['komut'], onbellek)
    eslesme = re.search(kayit['ayikla'], cikti)
    if not eslesme:
        son = cikti.strip().splitlines()[-1] if cikti.strip() else ''
        ayrinti = 'desen bulunamadi (rc=%d)' % rc
        if son:
            ayrinti += ' · ' + son[:160]
        return False, '-', ayrinti, '', rc
    parcalar = [g for g in eslesme.groups() if g is not None]
    deger = '/'.join(parcalar)
    satir = cikti.splitlines()[cikti[:eslesme.start()].count('\n')]
    # Bazi ham kanit satirlari commit/tree gibi degisken provenance tasir;
    # ham_grup yalniz eslesen sayisal parcayi saklar, iddia zayiflamaz.
    if kayit.get('ham_grup'):
        satir = eslesme.group(0)
    beklenen_rc = int(kayit.get('rc_beklenen', 0))
    if rc != beklenen_rc:
        return False, deger, 'rc=%d (beklenen %d)' % (rc, beklenen_rc), satir, rc
    if deger != kayit['beklenen']:
        return False, deger, ('beyan %s, olcum %s'
                              % (kayit['beklenen'], deger)), satir, rc
    return True, deger, '', satir, rc


def olc(kayit, onbellek, kanit):
    """Taze olcum + saklanan ham kanit. Uc celiski de kirmizi sayilir."""
    gecti, deger, ayrinti, satir, rc = taze(kayit, onbellek)
    if not gecti:
        return False, deger, ayrinti
    if kanit['komut'] != kayit['komut']:
        return False, deger, 'ham kanit farkli komuttan uretilmis'
    if int(kanit['rc']) != rc:
        return False, deger, ('ham kanit rc=%s, guncel rc=%d'
                              % (kanit['rc'], rc))
    if kanit['deger'] != kayit['beklenen']:
        return False, deger, ('ham kanit degeri %s, beyan %s'
                              % (kanit['deger'], kayit['beklenen']))
    if kayit.get('kapi'):
        if ham_normalize(kanit['ham']) != ham_normalize(satir):
            return False, deger, ('ham kanit guncel zarf degeriyle ayni degil — '
                                  'make iddia-yaz')
        return True, deger, ''
    eslesme = re.search(kayit['ayikla'], kanit['ham'])
    if not eslesme:
        return False, deger, 'ham kanit kendi desenine uymuyor'
    ham_deger = '/'.join(g for g in eslesme.groups() if g is not None)
    if ham_deger != kayit['beklenen']:
        return False, deger, ('ham kanit beyanla celisiyor: %s != %s'
                              % (ham_deger, kayit['beklenen']))
    ham_kanit = kanit['ham']
    ham_satir = satir
    if kayit.get('ham_maske'):
        # Bazi satirlar ortama gore degisen sayac tasir (ornegin ignored
        # dosya sayisi); yalniz o alan karsilastirmada maskelenir, satirin
        # geri kalani birebir ayni kalmak zorundadir.
        ham_kanit = re.sub(kayit['ham_maske'], '<DEGISKEN>', ham_kanit)
        ham_satir = re.sub(kayit['ham_maske'], '<DEGISKEN>', ham_satir)
    if ham_kanit != ham_satir:
        return False, deger, ('ham kanit guncel cikti satiriyla ayni degil — '
                              'make iddia-yaz')
    return True, deger, ''


def _gha_kacis(metin):
    """GitHub Actions workflow komutu icin kacis.

    Runner `::error::` satirlarinda `%`, CR ve LF ayirici olarak kullanilir;
    bunlar kacarilmazsa annotation bozulur veya satir bolunur.
    """
    return (str(metin).replace('%', '%25')
            .replace('\r', '%0D').replace('\n', '%0A'))


def gha_hata(baslik, mesaj):
    """CI'da `::error::` annotation satiri uret; yerelde bos dize.

    Yalniz GitHub Actions ortaminda yazilir (GITHUB_ACTIONS=true). Boylece
    yerel/`make iddia` cikitisi harfi harfine ayni kalir: yesil akis ve
    mevcut log satiri degismez; annotation yalniz kirmizi job ozetinde gorunur.
    """
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        return ''
    return '::error title=%s::%s' % (_gha_kacis(baslik), _gha_kacis(mesaj))


def _kisa(metin, sinir=64):
    metin = ' '.join(str(metin).split())
    return metin if len(metin) <= sinir else metin[:sinir - 1] + '…'


DOKUMAN_HEDEF = re.compile(r'^([A-Za-z0-9_.-]+):(?!=)', re.M)
DOKUMAN_JOB = re.compile(
    r'(?<![\w-])(job(?:s)?|iş(?:ler[iı]?|i)?)(?![\w-])', re.I)
DOKUMAN_TARIH = re.compile(
    r'^(DERSLER|DEVIR|OLCUM|DENETIM)', re.I)


def _dokuman_dosyalari(kok):
    """Denetlenecek guncel belgeler; tarihli kayitlar yalniz komut icin."""
    dosyalar = [kok / 'README.md', kok / 'README.en.md',
                kok / 'README.tr.md', kok / 'PROOF.md']
    for dizin in (kok / 'docs', kok / 'docs' / 'EN'):
        if dizin.is_dir():
            dosyalar.extend(sorted(dizin.glob('*.md')))
    return [p for p in dosyalar if p.is_file()]


def _make_hedefleri(kok):
    try:
        metin = (kok / 'Makefile').read_text(encoding='utf-8')
    except OSError as exc:
        raise DefterHatasi('Makefile okunamadi: %s' % exc)
    hedefler = set()
    for m in DOKUMAN_HEDEF.finditer(metin):
        if m.group(1) != '.PHONY':
            hedefler.add(m.group(1))
    if not hedefler:
        raise DefterHatasi('Makefile: hic hedef bulunamadi')
    return hedefler


def _workflow_joblari(kok):
    """Workflow job anahtarlari ve gorunen name etiketleri."""
    anahtarlar, adlar = set(), set()
    for p in sorted((kok / '.github' / 'workflows').glob('*.yml')):
        try:
            satirlar = p.read_text(encoding='utf-8').splitlines()
        except OSError as exc:
            raise DefterHatasi('%s okunamadi: %s' % (p, exc))
        jobs = False
        for satir in satirlar:
            if satir.strip() == 'jobs:':
                jobs = True
                continue
            if jobs and satir and not satir.startswith(' '):
                jobs = False
            if not jobs:
                continue
            m = re.match(r'^  ([A-Za-z0-9_-]+):\s*$', satir)
            if m:
                anahtarlar.add(m.group(1))
            m = re.match(r'^    name:\s*(.*?)\s*$', satir)
            if m:
                adlar.add(m.group(1).strip('"\' '))
    if not anahtarlar:
        raise DefterHatasi('workflow: hic job bulunamadi')
    return anahtarlar, adlar


def _make_komutu(satir):
    """Bir shell satirindan ilk make hedefini cikar; yoksa None."""
    s = satir.strip()
    if s.startswith('$ '):
        s = s[2:].lstrip()
    if not re.match(r'^make(?:\s|$)', s):
        return None
    parcalar = s.split()[1:]
    i = 0
    while i < len(parcalar):
        parca = parcalar[i]
        if parca.startswith('-'):
            if parca in ('-C', '-f', '--file', '--directory') \
                    and i + 1 < len(parcalar):
                i += 2
            else:
                i += 1
            continue
        if re.match(r'^[A-Za-z_][A-Za-z0-9_]*=', parca):
            i += 1
            continue
        if parca.startswith('$') or parca.startswith('('):
            return None
        return parca.strip('`')
    return None


def _inline_make(metin):
    """Bir inline code span'indeki make komutunu hedefe indir."""
    m = re.search(r'(?:^|[;&|]\s*)make\b(.*)$', metin)
    return _make_komutu('make' + (m.group(1) if m else '')) if m else None


def dokuman_sozlesmesi(kok=KOK):
    """README/docs make hedeflerini ve CI job iddialarini gercek kaynakla sinar."""
    hedefler = _make_hedefleri(kok)
    joblar, job_adlari = _workflow_joblari(kok)
    dosyalar = _dokuman_dosyalari(kok)
    bulgular = []
    make_sayisi = 0
    job_sayisi = 0
    for p in dosyalar:
        try:
            metin = p.read_text(encoding='utf-8')
        except OSError as exc:
            raise DefterHatasi('%s okunamadi: %s' % (p.relative_to(kok), exc))
        # Fenced bloklarda yalniz satir basindaki make komutu; aciklamali
        # orneklerdeki devam metni hedef sanilmaz.
        for fm in re.finditer(r'```[^\n]*\n(.*?)```', metin, re.S):
            bas = fm.start(1)
            for lm in re.finditer(r'^[ \t]*\$?[ \t]*make\b.*$',
                                  fm.group(1), re.M):
                hedef = _make_komutu(lm.group(0))
                if hedef is None:
                    continue
                make_sayisi += 1
                if hedef not in hedefler:
                    satir = metin[:bas + lm.start()].count('\n') + 1
                    bulgular.append(
                        'DOC-MAKE-01 %s:%d `make %s` — Makefile hedefi yok'
                        % (p.relative_to(kok), satir, hedef))
        # Inline code span: yalniz kendi basindaki make; boylece "GNU make
        # hatasi" gibi duz metin komut sayilmaz.
        for im in re.finditer(r'(?<!`)`([^`\n]+)`(?!`)', metin):
            hedef = _inline_make(im.group(1))
            if hedef is None:
                continue
            make_sayisi += 1
            if hedef not in hedefler:
                satir = metin[:im.start()].count('\n') + 1
                bulgular.append(
                    'DOC-MAKE-01 %s:%d `make %s` — Makefile hedefi yok'
                    % (p.relative_to(kok), satir, hedef))
        # Tarihli kayitlar tarihsel sozlesmeyi tasir; guncel job iddiasi
        # sayilmaz. Guncel belgelerde job anahtarini/gorunen adini ara.
        if DOKUMAN_TARIH.match(p.name):
            continue
        for no, satir in enumerate(metin.splitlines(), 1):
            m = DOKUMAN_JOB.search(satir)
            if not m:
                continue
            adaylar = []
            for tm in re.finditer(r'`([a-z][a-z0-9-]+)`', satir):
                ad = tm.group(1)
                if tm.end() <= m.start():
                    if m.start() - tm.end() <= 100:
                        adaylar.append(ad)
                elif tm.start() >= m.end():
                    # Yalniz job sozcugunun hemen ardindan gelen etiket;
                    # "... isinde uretir ve `artifact` adiyla" gibi uzak
                    # nesneler job adi sayilmaz.
                    ara = satir[m.end():tm.start()]
                    if re.fullmatch(r'[\s:!=()\[\],.\-]*', ara):
                        adaylar.append(ad)
            for ad in dict.fromkeys(adaylar):
                job_sayisi += 1
                if ad not in joblar and ad not in job_adlari:
                    bulgular.append(
                        'DOC-CI-01 %s:%d `%s` — workflow job adi yok'
                        % (p.relative_to(kok), no, ad))
    print('DOKUMAN SOZLESMESI — make hedefleri + CI job adlari')
    print('  Makefile hedefi=%d · workflow job=%d · belge=%d · '
          'make referansi=%d · job iddiasi=%d'
          % (len(hedefler), len(joblar), len(dosyalar), make_sayisi,
             job_sayisi))
    for bulgu in bulgular:
        print('FAIL ' + bulgu)
    if bulgular:
        print('DOKUMAN: FAIL — %d bulgu' % len(bulgular))
        return 1
    print('DOKUMAN: PASS — 0 bulgu')
    return 0


def _kaynak_satiri(dosya, alinti):
    """Alintinin kaynak dosyadaki 1-tabanli satir numarasi."""
    metin = _metin(dosya)
    bas = metin.find(alinti)
    if bas < 0:
        return '?'
    return metin[:bas].count('\n') + 1


def _json_anahtar_satiri(yol, anahtar):
    """JSON dosyasinda ust duzey bir anahtarin satir numarasi."""
    try:
        metin = Path(yol).read_text(encoding='utf-8')
    except OSError:
        return '?'
    desen = re.compile(r'^\s*"%s"\s*:' % re.escape(anahtar))
    for no, satir in enumerate(metin.splitlines(), 1):
        if desen.match(satir):
            return no
    return '?'


def _defter_satiri(eid):
    """Defterdeki `"id": "IDD-..."` satirini bul."""
    try:
        metin = DEFTER.read_text(encoding='utf-8')
    except OSError:
        return '?'
    desen = re.compile(r'^\s*"id"\s*:\s*"%s"' % re.escape(eid))
    for no, satir in enumerate(metin.splitlines(), 1):
        if desen.match(satir):
            return no
    return '?'


def _komut_goster(argv):
    """Komutu kabukta tekrar calistirilabilir bicimde goster."""
    goster = ['python3' if a == '{py}' else a for a in argv]
    # `python3 -c '...'` komutunu okunabilir tut: kod tek tirnaklarla dolu;
    # cift tirnakla sarmak `shlex.quote`un `'"'"'` gurultusunu onler.
    if (len(goster) == 3 and goster[0] == 'python3' and goster[1] == '-c'
            and '"' not in goster[2] and '\n' not in goster[2]):
        kod = goster[2].replace('\\', '\\\\').replace('$', '\\$')
        kod = kod.replace('`', '\\`')
        return 'python3 -c "%s"' % kod
    return ' '.join(shlex.quote(a) for a in goster)


def _kanit_denetle(eid, kanit, girdiler):
    """Tek kayit icin ham kanit semasini fail-closed denetle."""
    if not isinstance(kanit, dict):
        raise DefterHatasi('%s: olcum kaydi nesne degil' % eid)
    for alan in ('komut', 'rc', 'ham', 'deger'):
        if alan not in kanit:
            raise DefterHatasi('%s: olcum kaydinda "%s" yok' % (eid, alan))
    if not isinstance(kanit['komut'], list):
        raise DefterHatasi('%s: ham kanit komutu liste degil' % eid)
    if not isinstance(kanit['ham'], str) or not kanit['ham'].strip():
        raise DefterHatasi('%s: ham kanit bos' % eid)
    if not isinstance(kanit['deger'], str):
        raise DefterHatasi('%s: ham kanit degeri dize degil' % eid)
    ozetler = kanit.get('girdi_sha256')
    if not isinstance(ozetler, dict) or set(ozetler) != set(girdiler):
        raise DefterHatasi('%s: girdi_sha256 eksik/uyumsuz — `make iddia-yaz`'
                           % eid)
    for girdi, ozet in ozetler.items():
        if not isinstance(ozet, str) or not re.fullmatch(r'[0-9a-f]{64}', ozet):
            raise DefterHatasi('%s: %s girdi ozeti gecersiz' % (eid, girdi))


def tek_iz(eid, ag=False):
    """Tek bir iddiayi defter -> kaynak -> komut -> ham kanit -> hukum izle.

    Tam `make iddia` kosusundan farkli olarak yalniz secilen kaydi denetler;
    boylece baska bir satirin eski kaniti veya global kapsam sorunu bu izi
    kilitlemez. Secilen kaydin kendi semasi, alintisi ve kaniti fail-closed'dir.
    """
    defter = yukle()
    kayit = next((k for k in defter['iddialar'] if k['id'] == eid), None)
    if kayit is None:
        print('IZ FAIL — %s defterde yok' % eid)
        return 2

    # Yalniz secilen kaydin semasi ve kaynak alintisi; global kapsam/ozet
    # kapilari tam `make iddia` kosusunun isidir.
    denetle({'iddialar': [kayit]})
    kanit_yolu = ham_kanit_yolu(defter)
    olcum = olcum_yukle(kanit_yolu, gerekli=False)

    print('ATLAS — IDDIA IZI · %s' % eid)
    print('  iddia     : %s' % _kisa(kayit['iddia'], 94))
    print('  durum     : %s · beklenen=%s'
          % (kayit['durum'], kayit.get('beklenen', '—')))
    print('  defter    : %s:%s'
          % (DEFTER.relative_to(KOK), _defter_satiri(eid)))
    for kaynak in kayit['kaynaklar']:
        dosya = kaynak['dosya']
        print('  kaynak    : %s:%s · %s'
              % (dosya, _kaynak_satiri(dosya, kaynak['alinti']),
                 _kisa(kaynak['alinti'], 82)))
    if kayit['durum'] in ('OLCULDU', 'AG_GEREKLI'):
        print('  komut     : %s' % _komut_goster(kayit['komut']))
        print('  girdi     : %s' % ', '.join(kayit['girdiler']))

    durum = kayit['durum']
    if durum == 'BEYAN':
        print('  ham kanit : yok (beyan)')
        print('  gerekce   : %s' % _kisa(kayit['gerekce'], 100))
        print('  HUKUM: BEYAN — yeniden kosulmaz; PASS sayilmaz')
        return 0
    if durum == 'OLCULMEDI':
        print('  ham kanit : yok (olculmedi)')
        print('  gerekce   : %s' % _kisa(kayit['gerekce'], 100))
        print('  HUKUM: OLCULMEDI — yeniden uretilemez; PASS sayilmaz')
        return 2
    if durum == 'AG_GEREKLI' and not ag:
        print('  ham kanit : yok (ag gerekli)')
        print('  HUKUM: OLCULMEDI — ag gerekli; --ag ile kosun')
        return 2

    kanit = (olcum.get('olcumler') or {}).get(eid)
    if durum == 'OLCULDU':
        if kanit is None:
            print('  ham kanit : YOK')
            print('  HUKUM: FAIL — ham kanit yok; once `make iddia-yaz`')
            return 2
        _kanit_denetle(eid, kanit, kayit['girdiler'])
        bayat = []
        for girdi in kayit['girdiler']:
            once = kanit['girdi_sha256'][girdi]
            simdi = _girdi_ozeti(girdi)
            if once != simdi:
                bayat.append((girdi, once, simdi))
        if bayat:
            for girdi, once, simdi in bayat:
                print('  girdi     : BAYAT %s · %s -> %s'
                      % (girdi, once[:12], simdi[:12]))
            print('  HUKUM: BAYAT — girdi olcumden sonra degisti; once '
                  '`make iddia-yaz`')
            return 2

    onbellek = {}
    taze_ok, _, taze_ayrinti, guncel, rc = taze(kayit, onbellek)
    if durum == 'OLCULDU':
        gecti, deger, ayrinti = olc(kayit, onbellek, kanit)
        print('  ham kanit : %s:%s · rc=%s · deger=%s'
              % (kanit_yolu.relative_to(KOK),
                 _json_anahtar_satiri(kanit_yolu, eid), kanit['rc'],
                 kanit['deger']))
        print('              %s' % _kisa(kanit['ham'], 120))
    else:
        # AG_GEREKLI canli olcumun kalici ham kaniti yoktur.
        gecti, deger, ayrinti = taze_ok, '-', taze_ayrinti
    if guncel:
        print('  guncel    : rc=%d · %s' % (rc, _kisa(guncel, 120)))
    else:
        print('  guncel    : rc=%d · %s' % (rc, _kisa(ayrinti or 'cikti yok', 120)))
    if gecti:
        print('  HUKUM: PASS — defter -> komut -> ham kanit -> guncel cikti tuttu')
        return 0
    print('  neden     : %s' % _kisa(ayrinti or 'bilinmeyen', 120))
    if rc in (124, 125) or (durum == 'AG_GEREKLI' and rc == 2):
        print('  HUKUM: OLCULMEDI — komut calistirilamadi (rc=%d)' % rc)
        return 2
    print('  HUKUM: FAIL — %s' % eid)
    return 1


def main(argv):
    if '--dokuman' in argv:
        kok = KOK
        for i, arg in enumerate(argv):
            if arg == '--kok' and i + 1 < len(argv):
                kok = Path(argv[i + 1])
        try:
            return dokuman_sozlesmesi(kok)
        except DefterHatasi as exc:
            print('DOKUMAN: FAIL — %s' % exc)
            return 2
    ag = '--ag' in argv
    yaz = '--yaz' in argv
    hizli = '--hizli' in argv
    kanit_goster = '--kanit' in argv
    iz = None
    sadece = set()
    for i, arg in enumerate(argv):
        if arg == '--sadece' and i + 1 < len(argv):
            sadece = {x.strip() for x in argv[i + 1].split(',') if x.strip()}
        elif arg == '--iz':
            if i + 1 >= len(argv) or argv[i + 1].startswith('--'):
                print('KULLANIM: --iz IDD-48')
                return 2
            iz = argv[i + 1]
        elif arg.startswith('--iz='):
            iz = arg.split('=', 1)[1]
    if iz and (yaz or hizli or sadece):
        print('KULLANIM: --iz, --yaz/--hizli/--sadece ile birlikte kullanilamaz')
        return 2
    if iz:
        try:
            return tek_iz(iz, ag)
        except DefterHatasi as e:
            print('IZ FAIL — defter: %s' % e)
            return 2
    if yaz and sadece:
        print('DEFTER BOZUK: --yaz ile --sadece birlikte kullanilamaz')
        print('HUKUM: DEFTER BOZUK — hicbir iddia olculmedi')
        return 2
    if yaz and hizli:
        print('DEFTER BOZUK: --yaz ile --hizli birlikte kullanilamaz — '
              'kismi anlik goruntu tam kaniti siler')
        print('HUKUM: DEFTER BOZUK — hicbir iddia olculmedi')
        return 2
    try:
        defter = yukle()
        kanit_yolu = ham_kanit_yolu(defter)
        denetle(defter)
        defter_ozeti = ozet_denetle(defter)
        if yaz:
            olcum = {'olcumler': {}}
        else:
            olcum = olcum_yukle(kanit_yolu, gerekli=True)
            denetle_olcum(defter, olcum, hizli)
    except DefterHatasi as e:
        print('DEFTER BOZUK: %s' % e)
        print('IDDIA FAIL — defter: %s' % e)
        # Defter bozuksa beyan/olcum yok; yine de kirmizi job ozeti adlandirilsin.
        annotation = gha_hata('iddia FAIL: defter', 'defter: %s' % e)
        if annotation:
            print(annotation)
        print('HUKUM: DEFTER BOZUK — hicbir iddia olculmedi')
        return 2

    try:
        kapsam_denetimi = kapsam_denetle(defter)
    except DefterHatasi as e:
        print('KAPSAM BOZUK: %s' % e)
        annotation = gha_hata('iddia FAIL: kapsam', 'kapsam istisnasi: %s' % e)
        if annotation:
            print(annotation)
        print('HUKUM: KAPSAM BOZUK — kapsam istisnasi gecersiz')
        return 2

    kapsam = defter.get('kapsam') or {}
    print('ATLAS — iddia defteri · %s' % DEFTER.relative_to(KOK))
    print('defter ozeti: %s' % defter_ozeti)
    print('ham kanit: %s' % kanit_yolu.relative_to(KOK))
    print('kapsam: %s' % ' · '.join(kapsam_denetimi['dosyalar']))
    for haric in kapsam.get('haric') or []:
        print('  haric: %s — %s' % (haric.get('desen'), haric.get('neden')))
    print('sayisal kapsam: %d iddia · alintida=%d · istisnada=%d'
          % (kapsam_denetimi['sayisal'], kapsam_denetimi['kapsanan'],
             kapsam_denetimi['istisna']))
    if kapsam_denetimi['eksikler']:
        eksikler = kapsam_denetimi['eksikler']
        print()
        print('KAPSAM FAIL — %d sayisal iddia defterde ya da gerekceli '
              'istisnada yok:' % len(eksikler))
        for dosya, satir_no, jeton, metin in eksikler[:20]:
            print('  %s:%d · %r · %s'
                  % (dosya, satir_no, jeton, _kisa(metin, 96)))
        if len(eksikler) > 20:
            print('  ... ve %d tane daha' % (len(eksikler) - 20))
        print('  Cozum: iddiayi deftere satir olarak ekleyin (komut + alinti '
              '+ beklenen) veya kapsam.sayisal_istisna icinde dar bir desen '
              've gerekce tanimlayin.')
        print('HUKUM: KAPSAM BOZUK — public sayisal iddialar defterle '
              'eslesmiyor')
        return 2
    if sadece:
        print('filtre: %s' % ', '.join(sorted(sadece)))
    if yaz:
        print('kip: YAZ — ham kanit anlik goruntusu yenilenecek')
    elif hizli:
        print('kip: HIZLI — dogrula/mutasyon satirlari atlanir (PASS degil)')
    print()

    yaz_girdileri = {}
    if yaz:
        try:
            for kayit in defter['iddialar']:
                if kayit['durum'] == 'OLCULDU':
                    yaz_girdileri[kayit['id']] = {
                        g: _girdi_ozeti(g) for g in kayit['girdiler']}
        except DefterHatasi as e:
            print('HAM KANIT YAZILMADI: %s' % e)
            return 2
    else:
        zaman, bayat = girdi_bayat(defter, olcum, sadece)
        if bayat:
            bayat_yaz(zaman, bayat)
            return 2

    onbellek = {}
    komutlar = _tekil_komutlar(defter, sadece, ag, yaz, hizli)
    if komutlar:
        print('  olcum: %d tekil komut paralel kosuldu' % len(komutlar))
    _paralel_olc(komutlar, onbellek)
    satirlar = []
    yeni_olcum = {}
    for kayit in defter['iddialar']:
        eid = kayit['id']
        if sadece and eid not in sadece:
            continue
        durum = kayit['durum']
        ilk_kaynak = kayit['kaynaklar'][0]['dosya']
        kanit_metni = ''
        if durum == 'OLCULDU' and hizli and agir_mi(kayit):
            satirlar.append(('ATLANDI', eid, kayit['iddia'], '—',
                             'hizli kip — pahali komut kosulmadi (PASS degil)',
                             ilk_kaynak, durum, ''))
        elif durum == 'OLCULDU':
            if yaz:
                gecti, deger, ayrinti, ham, rc = taze(kayit, onbellek)
                if gecti:
                    try:
                        girdi_ozetleri = {g: _girdi_ozeti(g)
                                          for g in kayit['girdiler']}
                    except DefterHatasi as e:
                        print('  HAM KANIT YAZILMADI: %s' % e)
                        return 2
                    if girdi_ozetleri != yaz_girdileri.get(eid):
                        print('  HAM KANIT YAZILMADI: %s girdisi olcum '
                              'sirasinda degisti' % eid)
                        return 2
                    yeni_olcum[eid] = {'komut': kayit['komut'], 'rc': rc,
                                       'ham': ham, 'deger': deger,
                                       'girdi_sha256': girdi_ozetleri}
                    kanit_metni = ham
            else:
                gecti, deger, ayrinti = olc(kayit, onbellek,
                                            olcum['olcumler'][eid])
                if gecti:
                    kanit_metni = olcum['olcumler'][eid]['ham']
            etiket = 'PASS' if gecti else 'FAIL'
            not_metni = ayrinti or ('= %s' % kayit['beklenen'])
            satirlar.append((etiket, eid, kayit['iddia'], deger, not_metni,
                             ilk_kaynak, durum, kanit_metni))
        elif durum == 'AG_GEREKLI' and ag:
            # Canli olcumun kalici ham kaniti yoktur; --ag anlik olcer.
            # rc=2 dis servisin olculemedigini soyler; bunu sahte FAIL'e
            # cevirmeyiz, AG olarak ayirir ve exit 2 ile raporlariz.
            gecti, deger, ayrinti, ham, rc = taze(kayit, onbellek)
            if not gecti and rc == 2:
                satirlar.append(('AG', eid, kayit['iddia'], '—',
                                 'ag/dis servis yok — olculemedi · %s' % ayrinti,
                                 ilk_kaynak, durum, ''))
            else:
                etiket = 'PASS' if gecti else 'FAIL'
                not_metni = ayrinti or ('= %s (canli)' % kayit['beklenen'])
                satirlar.append((etiket, eid, kayit['iddia'], deger, not_metni,
                                 ilk_kaynak, durum, ham if gecti else ''))
        elif durum == 'AG_GEREKLI':
            satirlar.append(('AG', eid, kayit['iddia'], '—',
                             'ham kanit yok (ag gerekli) — kosulmadi',
                             ilk_kaynak, durum, ''))
        elif durum == 'BEYAN':
            satirlar.append(('BEYAN', eid, kayit['iddia'], '—',
                             'ham kanit yok (beyan) — %s'
                             % _kisa(kayit['gerekce'], 58),
                             ilk_kaynak, durum, ''))
        else:
            satirlar.append(('OLCULMEDI', eid, kayit['iddia'], '—',
                             'ham kanit yok (olculmedi) — %s'
                             % _kisa(kayit['gerekce'], 54),
                             ilk_kaynak, durum, ''))

    for etiket, eid, iddia, deger, not_metni, dosya, _durum, kanit in satirlar:
        print('  %-9s %-7s %-34s %-12s %s'
              % (etiket, eid, _kisa(iddia, 34), deger, not_metni))
        print('  %-9s %-7s kaynak: %s' % ('', '', dosya))
        if kanit_goster and kanit:
            print('  %-9s %-7s kanit: %s' % ('', '', _kisa(kanit, 120)))

    olculen = [s for s in satirlar if s[0] in ('PASS', 'FAIL')]
    kalan = [s for s in satirlar if s[0] == 'FAIL']

    if kalan:
        beklenenler = {k['id']: k.get('beklenen', '—')
                       for k in defter['iddialar']}
        kaynaklar = {}
        for kayit in defter['iddialar']:
            kaynaklar[kayit['id']] = ', '.join(dict.fromkeys(
                x['dosya'] for x in kayit['kaynaklar']))
        ozetler = ['%s: beyan=%s · olcum=%s · kaynak=%s · %s'
                   % (s[1], beklenenler.get(s[1], '—'), s[3],
                      kaynaklar.get(s[1], '—'), s[4]) for s in kalan]
        print('IDDIA FAIL — ' + ' | '.join(ozetler))
        # Ayni tek satirlik ozet, kirmizi job ozetinde de gorunsun: her
        # basarisiz iddia icin bir annotation (beyan · olcum · kaynak).
        for ozet in ozetler:
            annotation = gha_hata('iddia FAIL: %s' % ozet.split(':', 1)[0], ozet)
            if annotation:
                print(annotation)
    ag_sayisi = len([s for s in satirlar if s[0] == 'AG'])
    beyan = len([s for s in satirlar if s[0] == 'BEYAN'])
    olculmedi = len([s for s in satirlar if s[0] == 'OLCULMEDI'])
    atlandi = len([s for s in satirlar if s[0] == 'ATLANDI'])

    print()
    if hizli:
        print('  olculdu=%d · gecen=%d · kalan=%d · atlandi=%d · ag=%d · '
              'beyan=%d · olculmedi=%d'
              % (len(olculen), len(olculen) - len(kalan), len(kalan),
                 atlandi, ag_sayisi, beyan, olculmedi))
    else:
        print('  olculdu=%d · gecen=%d · kalan=%d · ag=%d · beyan=%d · '
              'olculmedi=%d'
              % (len(olculen), len(olculen) - len(kalan), len(kalan),
                 ag_sayisi, beyan, olculmedi))
    if yaz:
        if kalan:
            print('  HUKUM: FAIL — ham kanit yazilmadi: %s'
                  % ', '.join(s[1] for s in kalan))
            for s in kalan:
                print('    · %s: %s' % (s[1], s[4]))
            return 1
        harita = {}
        for kayit in defter['iddialar']:
            if kayit['durum'] != 'OLCULDU':
                continue
            for girdi in kayit['girdiler']:
                harita.setdefault(girdi, []).append(kayit['id'])
        veri = {
            '_aciklama': ('Her OLCULDU iddiasinin son olculen HAM cikti satiri. '
                          'tools/iddia.py bu satirin guncel komut ciktisinda '
                          'birebir ayni olmasini ve beyanla tutmasini ister. '
                          'girdi_haritasi olculen dosya/dizini onu kullanan '
                          'IDD-* satirlarina baglar.'),
            'zaman': datetime.datetime.now(datetime.timezone.utc)
                             .strftime('%Y-%m-%dT%H:%M:%SZ'),
            'girdi_haritasi': harita,
            'olcumler': yeni_olcum,
        }
        kanit_yolu.write_text(json.dumps(veri, ensure_ascii=False, indent=2) + '\n',
                              encoding='utf-8')
        print('  HAM KANIT YAZILDI: %s (%d satir)'
              % (kanit_yolu.relative_to(KOK), len(yeni_olcum)))
        return 0
    if kalan:
        print('  HUKUM: FAIL — %s' % ', '.join(s[1] for s in kalan))
        for s in kalan:
            print('    · %s: %s' % (s[1], s[4]))
        return 1
    if ag and ag_sayisi:
        print('  HUKUM: OLCULMEDI — %d ag iddiasi dis servis olmadan kosulamadi'
              % ag_sayisi)
        return 2
    if not olculen:
        print('  HUKUM: OLCULMEDI — filtrelenen defterde OLCULDU satiri yok')
        return 2
    if hizli:
        print('  HUKUM: HIZLI — %d/%d hizli iddia gecti; %d agir iddia '
              'ATLANDI (PASS sayilmadi)'
              % (len(olculen) - len(kalan), len(olculen), atlandi))
        print('  NOT: tam kosu icin `make iddia`.')
    else:
        print('  HUKUM: PASS — %d/%d olculen iddia ham kanitiyla beyanla ayni'
              % (len(olculen) - len(kalan), len(olculen)))
    if ag_sayisi or beyan or olculmedi:
        print('  NOT: %d ag, %d beyan, %d olculmedi ayri sayildi — PASS degil.'
              % (ag_sayisi, beyan, olculmedi))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
