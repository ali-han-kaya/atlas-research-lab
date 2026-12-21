#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sir_kapisi — canli kimlik bilgisi tasiyan DSN'i commit/push etmeden durdurur.

KURALLAR
  R1 canli-dsn   : postgres(ql)://<kullanici>:<parola>@<host>
  R2 neon-token  : npg_<8+ karakter>
  R3 openai      : sk- veya sk-proj-<24+ alfanumerik>
  R4 github      : ghp_<30+ alfanumerik>
  R5 aws         : AKIA<16 buyuk harf/rakam>
  R6 slack       : xox[bap]-<10+ karakter>
  R7 google      : AIza<35 karakter>
  R8 private-key : PEM basligi + 64+ base64 satiri

  R9 yol-cakismasi: ayni commit'te buyuk/kucuk harf veya NFC/NFD farki
  yuzunden ayni anahtara dusen iki farkli yol bulunamaz. `--staged` tam
  indeks agacini, `--push` yeni commit'lerin agaclarini denetler.

  Desen listesi TEK kaynaktan gelir: `sir_desenleri.SIR_KALIPLARI` ve
  `sir_desenleri.ANAHTAR`. `dogrula` ve `yayinla` ile ayni listedir.

YER TUTUCULAR GECER (engellenmez):
  NEON_KULLANICI:NEON_PAROLA · KULLANICI:PAROLA · USER:PASSWORD
  <kullanici>:<parola> · ${DB_USER}:${DB_PASS} · $DB_USER:$DB_PASS

  Karar PAROLA uzerinden verilir: parola sarili ($AD, ${AD}, $(...), <...>)
  ya da adli yer tutucu degilse DSN canli sayilir; kullanici adinin yer
  tutucu olmasi tek basina yetmez. Adli yer tutucu ancak iki taraf da adli
  yer tutucuyse gecer. Maske (`***`, `...`) kabul edilmez: kisa bir gercek
  degerden ayirt edilemez.

KULLANIM
  python3 tools/sir_kapisi.py --staged          # indeksteki degisiklikler (pre-commit)
  python3 tools/sir_kapisi.py --tum             # calisma agaci (CI)
  python3 tools/sir_kapisi.py --dosyalar a b    # verilen dosyalar
  python3 tools/sir_kapisi.py --mesaj <dosya>   # commit-msg: mesaj satirlari
  python3 tools/sir_kapisi.py --aralik A..B     # commit araligi
  python3 tools/sir_kapisi.py --push YEREL UZAK REMOTE
                                                # pre-push: yalniz YENI commit'ler;
                                                # eski gecmis yalniz sayilir, engellemez

CIKIS: 0 temiz · 1 bulgu · 2 kullanim/aralik/olculemedi hatasi
OLCULEMEDI (rc=2): git show/diff rc!=0 veya dosya UTF-8 cozulemiyor.
SIR DEGERI BASILMAZ: yalniz dosya, satir, kural adi ve sayi yazilir.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata

from sir_desenleri import ANAHTAR, SIR_KALIPLARI

PAT_DSN = dict(SIR_KALIPLARI)['postgres-dsn']
PAT_HUNK = re.compile(r'@@ -\d+(?:,\d+)? \+(\d+)')
PAT_KOSELI = re.compile(r'<[^<>]*>\Z')
PAT_DEGISKEN = re.compile(r'\$(?:[A-Z_][A-Z0-9_]*|\{[^}]*\}|\([^)]*\))\Z')
SIFIR = '0' * 40
TABAN = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     'sir_gecmis_taban.json')
TABAN_SEMA = 'ATLAS-SIR-GECMIS/v1'

KULLANICI_YER = {'NEON_KULLANICI', 'KULLANICI', 'USER', 'USERNAME',
                 'DB_USER', 'DB_KULLANICI', 'ROL'}
PAROLA_YER = {'NEON_PAROLA', 'PAROLA', 'PASSWORD', 'SIFRE',
              'CHANGEME', 'DEGISTIR', 'PLACEHOLDER'}

ATLA_DIZIN = {'.git', '__pycache__', 'node_modules', '.pytest_cache',
              '.ruff_cache', '.venv', '.venv-token'}
ATLA_UZANTI = {'.pyc', '.pyo', '.png', '.jpg', '.jpeg', '.gif', '.pdf',
               '.zip', '.bundle', '.woff', '.woff2', '.ttf'}

# CI'nin (dogrula/yayinla/yayin_kapisi) muaf tuttugu belgelenmis fikstur
# satirlari. Ayni muafiyet pre-commit ve pre-push'ta da gecerli olmali.
FIKSTUR_DOSYALARI = {
    'docs/OLCUM-02-CANLI-KOSU.md',
    'KOMUT_TOOLKIT_v4/ARACLAR/betikler/v4_selftest.py',
}
FIKSTUR_DOSYASI = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               'secret_fixtures.json')


class Olculemedi(Exception):
    """Kapinin olcemedigi durum: PASS degil, rc=2."""


def _sarili(x):
    """<...>, ${...}, $(...), $BUYUK_AD bicimleri yer tutucudur."""
    return bool(PAT_KOSELI.match(x) or PAT_DEGISKEN.match(x))


def yer_tutucu(kullanici, parola):
    """Parola yer tutucuysa DSN canli degildir; kullanici adi tek basina yetmez."""
    if _sarili(parola):
        return True
    return (kullanici.upper() in KULLANICI_YER
            and parola.upper() in PAROLA_YER)


def _satir_kurallari(satir):
    """Tek satirdaki (kural, eslesen degerin ozeti); deger dondurulmez."""
    for m in PAT_DSN.finditer(satir):
        if not yer_tutucu(m.group(1), m.group(2)):
            yield 'canli-dsn', _satir_hash(m.group(0))
    for ad, kalip in SIR_KALIPLARI:
        if ad == 'postgres-dsn':
            continue
        m = kalip.search(satir)
        if not m:
            continue
        yield ('neon-token' if ad == 'neon' else ad), _satir_hash(m.group(0))


def _fikstur():
    """(dosya, satir_sha256) muafiyet kumesi; manifest yoksa bos."""
    try:
        with open(FIKSTUR_DOSYASI, encoding='utf-8') as f:
            veri = json.load(f)
        kayitlar = veri.get('fiksturler') if isinstance(veri, dict) else None
        if not isinstance(kayitlar, list):
            raise ValueError('fiksturler listesi yok')
        kume = set()
        for kayit in kayitlar:
            if not isinstance(kayit, dict):
                raise ValueError('fikstur kaydi nesne degil')
            dosya = str(kayit.get('dosya', '')).replace('\\', '/')
            h = str(kayit.get('satir_sha256', ''))
            if (dosya not in FIKSTUR_DOSYALARI
                    or not re.fullmatch(r'[0-9a-f]{64}', h)):
                raise ValueError('gecersiz fikstur kaydi')
            kume.add((dosya, h))
        return kume
    except (OSError, ValueError):
        return set()


def _satir_hash(satir):
    return hashlib.sha256(satir.encode('utf-8')).hexdigest()


def _yol_anahtari(yol):
    """Casefold + NFC anahtari: harf ve normalizasyon farkini esitler."""
    return unicodedata.normalize(
        'NFC', unicodedata.normalize('NFC', yol).casefold())


def yol_cakismalari(yollar):
    """Ayni harf/NFC anahtarina dusen yol gruplarini dondurur."""
    gruplar = {}
    for yol in sorted(set(yollar)):
        gruplar.setdefault(_yol_anahtari(yol), []).append(yol)
    return [sorted(grup) for grup in gruplar.values() if len(grup) > 1]


def _yol_bulgulari(yollar):
    """Yol cakismasi bulgulari: (None, 'A ↔ B', 0, 'yol-cakismasi', ozet)."""
    bulgular = []
    for grup in sorted(yol_cakismalari(yollar)):
        bulgular.append((None, ' ↔ '.join(grup), 0, 'yol-cakismasi',
                         _satir_hash('\0'.join(grup))))
    return bulgular


def _git_yol_listesi(argumanlar, hata):
    """git ls-files/ls-tree -z ciktisini ham UTF-8 yollara cevirir."""
    r = subprocess.run(['git'] + list(argumanlar), capture_output=True,
                       timeout=120)
    if r.returncode != 0:
        raise Olculemedi(hata)
    try:
        return [parca.decode('utf-8') for parca in r.stdout.split(b'\0')
                if parca]
    except UnicodeDecodeError:
        raise Olculemedi('%s: yol UTF-8 cozulemedi' % hata)


def tara(metin, etiket, fikstur=None):
    """(commit, etiket, satir, kural) listesi. Metin asla basilmaz."""
    fikstur = fikstur or set()
    satirlar = metin.splitlines()
    bulgular = []
    for no, satir in enumerate(satirlar, 1):
        if (etiket, _satir_hash(satir)) in fikstur:
            continue
        for kural, imza in _satir_kurallari(satir):
            bulgular.append((None, etiket, no, kural, imza))
    for m in ANAHTAR.finditer(metin):
        no = metin.count('\n', 0, m.start()) + 1
        satir = satirlar[no - 1] if no - 1 < len(satirlar) else ''
        if (etiket, _satir_hash(satir)) in fikstur:
            continue
        bulgular.append((None, etiket, no, 'private-key',
                         _satir_hash(m.group(0))))
    return bulgular


def _git(*args):
    return subprocess.run(['git'] + list(args), capture_output=True, text=True)


def _rev_list(*args):
    r = _git('rev-list', *args)
    if r.returncode != 0:
        return None
    return r.stdout.split()


def _pem_bulgulari(kisa, yol, eklenen, bulgular, fikstur=None):
    """Eklenen satirlari birlestirip PEM blogunu arar; deger basilmaz."""
    if not eklenen or yol is None:
        return
    fikstur = fikstur or set()
    metin = '\n'.join(s for _no, s in eklenen)
    for m in ANAHTAR.finditer(metin):
        i = metin.count('\n', 0, m.start())
        if i < len(eklenen):
            no, satir = eklenen[i]
            if (yol, _satir_hash(satir)) in fikstur:
                continue
            bulgular.append((kisa, yol, no, 'private-key',
                             _satir_hash(m.group(0))))


def _blob_tara(sha, yol, kisa, bulgular, fikstur):
    """Ikili diff'te taranmayan YENI blob'u oku; olculemezse rc=2.

    --tum ile ayni bilinen ikili uzantilar (gif/pdf/zip...) atlanir; bunlar
    metin sır tasimaz. Uzantisiz .bin gibi blob'lar okunur ve sayilir.
    Bilinen ikili atlanirsa True doner; cagiran sayiyi basar.
    """
    if os.path.splitext(yol)[1] in ATLA_UZANTI:
        return True
    g = subprocess.run(['git', 'show', '%s:%s' % (sha, yol)], capture_output=True)
    if g.returncode != 0:
        raise Olculemedi('blob okunamadi: %s' % yol)
    try:
        metin = g.stdout.decode('utf-8')
    except UnicodeDecodeError:
        raise Olculemedi('blob UTF-8 cozulemedi: %s' % yol)
    for _s, _y, no, kural, imza in tara(metin, yol, fikstur):
        bulgular.append((kisa, yol, no, kural, imza))
    return False


def _commit_bulgulari(sha_listesi, fikstur=None):
    """Commit'lerin EKLEDIGI satirlardaki eslesmeler; icerik basilmaz.

    `--unified=0` baglam satiri uretmez: hunk basligindan sonra yalniz
    `+`/`-` satirlari gelir. Tum agaci taramak, eski bir commit'te duran
    siri yeni commit'in agacinda yeniden bulup push'u kilitler; bu yuzden
    yalnizca diff'in `+` satirlari taranir. PEM blogu birden cok satira
    yayilir; eklenen satirlar birlestirilerek aranir.
    """
    bulgular = []
    atlanan = []
    fikstur = fikstur or set()
    for sha in sha_listesi:
        # --first-parent: merge commit'lerinde git show varsayilan olarak
        # birlesik diff (`@@@`) uretir; bu bicimde eklenen satirlar
        # gorunmez. Ilk ebeveyne gore normal diff, merge'de giren siri
        # gorunur kilar. Tek ebeveynli commit'lerde davranis degismez.
        g = subprocess.run(
            ['git', 'show', '--first-parent', '--format=', '--unified=0',
             '--no-ext-diff', '--find-renames', sha],
            capture_output=True)
        if g.returncode != 0:
            raise Olculemedi('commit okunamadi: %s' % sha[:8])
        try:
            metin_commit = g.stdout.decode('utf-8')
        except UnicodeDecodeError:
            raise Olculemedi('commit UTF-8 cozulemedi: %s' % sha[:8])
        kisa = sha[:8]
        # Commit mesaji --format= ile hic gelmez; ayni satir ayristiricisiyla
        # ayri okunur. `git commit -m "postgresql://..."` da yakalanir.
        mesaj_g = subprocess.run(['git', 'show', '-s', '--format=%B', sha],
                                 capture_output=True)
        if mesaj_g.returncode != 0:
            raise Olculemedi('commit mesaji okunamadi: %s' % sha[:8])
        try:
            mesaj = mesaj_g.stdout.decode('utf-8')
        except UnicodeDecodeError:
            raise Olculemedi('commit mesaji UTF-8 cozulemedi: %s' % sha[:8])
        for _s, _y, no, kural, imza in tara(mesaj, '(commit mesaji)', fikstur):
            bulgular.append((kisa, '(commit mesaji)', no, kural, imza))
        yol = None
        hunkta = False
        yeni_satir = 0
        eklenen = []
        binary = False
        for satir in metin_commit.splitlines():
            if satir.startswith('diff --git '):
                _pem_bulgulari(kisa, yol, eklenen, bulgular, fikstur)
                if binary and yol is not None:
                    if _blob_tara(sha, yol, kisa, bulgular, fikstur):
                        atlanan.append((kisa, yol))
                parca = satir[len('diff --git '):].split(' b/')
                yol, hunkta, eklenen = (parca[1] if len(parca) == 2
                                        else None), False, []
                binary = False
                continue
            if (satir.startswith('Binary files ')
                    or satir.startswith('GIT binary patch')):
                binary = True
                continue
            m = PAT_HUNK.match(satir)
            if m:
                yeni_satir, hunkta = int(m.group(1)), True
                continue
            if not hunkta:
                if satir.startswith('+++ '):
                    p = satir[4:].strip()
                    if p == '/dev/null':
                        yol = None
                    else:
                        yol = p[2:] if p.startswith('b/') else p
                continue
            if not satir.startswith('+'):
                continue
            metin = satir[1:]
            eklenen.append((yeni_satir, metin))
            if (yol, _satir_hash(metin)) not in fikstur:
                for kural, imza in _satir_kurallari(metin):
                    bulgular.append((kisa, yol, yeni_satir, kural, imza))
            yeni_satir += 1
        _pem_bulgulari(kisa, yol, eklenen, bulgular, fikstur)
        if binary and yol is not None:
            if _blob_tara(sha, yol, kisa, bulgular, fikstur):
                atlanan.append((kisa, yol))
    return bulgular, atlanan


def _gez_hatasi(hata):
    """Okunamayan dizin sessizce atlanmasin: kapı fail-closed kalir."""
    raise Olculemedi('dizin okunamadi: %s' % (getattr(hata, 'filename', '?')))


def gez():
    """(yol, atlanma sebebi); sebep None ise dosya taranabilir."""
    for dirpath, dizinler, dosyalar in os.walk('.', onerror=_gez_hatasi):
        dizinler[:] = [d for d in dizinler if d not in ATLA_DIZIN]
        for ad in dosyalar:
            yol = os.path.relpath(os.path.join(dirpath, ad), '.')
            if os.path.splitext(ad)[1] in ATLA_UZANTI:
                yield yol, 'ikili uzanti'
                continue
            yield yol, None


def oku(yol):
    """(metin, sebep); sebep None degilse dosya olculemedi."""
    try:
        with open(yol, 'rb') as f:
            veri = f.read()
    except OSError:
        return None, 'okunamadi'
    try:
        return veri.decode('utf-8'), None
    except UnicodeDecodeError:
        return None, 'UTF-8 cozulemedi'


def tarama_staged():
    # R: yeniden adlandirilan dosyanin YENI yolu da taranmali. -M, kullanici
    # yapilandirmasindan bagimsiz olarak rename tespitini sabitler; R yoksa
    # git dosyayi A olarak gosterir ve yeni icerik yine taranir.
    r = subprocess.run(['git', 'diff', '--cached', '--name-only',
                        '--diff-filter=ACMRTU', '-M', '-z'],
                       capture_output=True, timeout=120)
    if r.returncode != 0:
        raise Olculemedi('staged liste okunamadi')
    try:
        staged = [parca.decode('utf-8') for parca in r.stdout.split(b'\0')
                  if parca]
    except UnicodeDecodeError:
        raise Olculemedi('staged liste UTF-8 cozulemedi')
    indeks = _git_yol_listesi(
        ['ls-files', '-z', '--cached', '--full-name'],
        'staged yol listesi okunamadi')
    bulgular = _yol_bulgulari(indeks)
    cozulemedi = []
    atlanan = []
    fikstur = _fikstur()
    for yol in staged:
        if os.path.splitext(yol)[1] in ATLA_UZANTI:
            atlanan.append((yol, 'ikili uzanti'))
            continue
        g = subprocess.run(['git', 'show', ':%s' % yol], capture_output=True)
        if g.returncode != 0:
            raise Olculemedi('staged dosya okunamadi: %s' % yol)
        try:
            icerik = g.stdout.decode('utf-8')
        except UnicodeDecodeError:
            cozulemedi.append((yol, 'UTF-8 cozulemedi'))
            continue
        bulgular += tara(icerik, yol, fikstur)
    return bulgular, cozulemedi, atlanan


def tarama_tum():
    bulgular = []
    cozulemedi = []
    atlanan = []
    fikstur = _fikstur()
    for yol, sebep in gez():
        if sebep:
            atlanan.append((yol, sebep))
            continue
        metin, okuma_sebebi = oku(yol)
        if metin is None:
            cozulemedi.append((yol, okuma_sebebi))
        else:
            bulgular += tara(metin, yol, fikstur)
    return bulgular, cozulemedi, atlanan


def tarama_dosyalar(yollar):
    bulgular = []
    cozulemedi = []
    fikstur = _fikstur()
    for yol in yollar:
        metin, sebep = oku(yol)
        if metin is None:
            cozulemedi.append((yol, sebep))
        else:
            bulgular += tara(metin, yol, fikstur)
    return bulgular, cozulemedi


def tarama_mesaj(yol):
    """Commit-msg kancasinin verdigi mesaj dosyasini ayni ayristiriciyla tarar."""
    try:
        with open(yol, 'rb') as f:
            veri = f.read()
    except OSError:
        print('SIR-KAPISI OLCULEMEDI — mesaj okunamadi')
        return None
    try:
        metin = veri.decode('utf-8')
    except UnicodeDecodeError:
        print('SIR-KAPISI OLCULEMEDI — mesaj UTF-8 cozulemedi')
        return None
    return tara(metin, '(commit mesaji)', _fikstur())


def tarama_aralik(aralik):
    """Commit araligindaki her commit icin icerik git'ten okunur, basilmaz."""
    sha_listesi = _rev_list(aralik)
    if sha_listesi is None:
        print('HATA: gecersiz aralik: %s' % aralik)
        return None
    return _commit_bulgulari(sha_listesi, _fikstur())


def yeni_commitler(yerel_sha, uzak_sha, uzak_ad):
    """Push ile remote'a YENI gidecek commit'ler.

    Yeni dalda uzak_sha sifirdir; remote'ta zaten bulunan tum commit'ler
    dislanir. Boylece 696 eski commit yeniden taranip push kilitlenmez.
    Remote tamamen bos ise (ilk push) `--remotes` bos kume verir ve tum
    commit'ler yeni sayilir.
    """
    if uzak_sha != SIFIR:
        return _rev_list('%s..%s' % (uzak_sha, yerel_sha))
    return _rev_list(yerel_sha, '--not', '--remotes=%s' % uzak_ad)


def eski_commitler(uzak_sha, uzak_ad):
    """Remote'ta zaten bulunan eski commit'ler (yalniz uyari sayimi)."""
    if uzak_sha != SIFIR:
        return _rev_list(uzak_sha)
    return _rev_list('--remotes=%s' % uzak_ad)


def _kural_sayilari(bulgular):
    sayilar = {}
    for _sha, _yol, _no, kural, _imza in bulgular:
        sayilar[kural] = sayilar.get(kural, 0) + 1
    return sayilar


def _bulgu_ozeti(bulgular):
    """Ayni (dosya, satir, kural, deger ozeti) tek kez; commit'ler yaninda."""
    tekil = {}
    for sha, yol, no, kural, imza in bulgular:
        tekil.setdefault((yol, no, kural, imza), set()).add(sha)
    for yol, no, kural, _imza in sorted(
            tekil, key=lambda k: (k[0] or '', k[1], k[2])):
        shalar = tekil[(yol, no, kural, _imza)]
        if no:
            print('BULGU %s:%d · %s · %s'
                  % (yol, no, kural, ','.join(sorted(shalar))))
        else:
            print('BULGU %s · %s · %s'
                  % (yol, kural, ','.join(sorted(shalar))))
    print('SIR-KAPISI FAIL — %d eslesme · %d dosya'
          % (len(tekil),
             len({yol for yol, _no, _kural, _imza in tekil})))


def _taban_oku(yol=TABAN):
    """Tam gecmis tabanini oku; yok/bozuksa None (pre-push onbellegi)."""
    try:
        with open(yol, encoding='utf-8') as f:
            veri = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(veri, dict) or veri.get('schema') != TABAN_SEMA:
        return None
    commit = veri.get('commit')
    kurallar = veri.get('kurallar')
    if not isinstance(commit, str) or not re.fullmatch(r'[0-9a-f]{40,64}',
                                                      commit):
        return None
    if not isinstance(kurallar, dict):
        return None
    sayilar = {}
    for ad, n in kurallar.items():
        if not isinstance(ad, str) or not isinstance(n, int) or n < 0:
            return None
        sayilar[ad] = n
    return {'commit': commit, 'kurallar': sayilar, 'toplam': sum(sayilar.values())}


def _taban_kapsar(taban, uzak_sha):
    """Uzak uc, tabanin taradigi gecmisin icinde mi? Icindeyse tarama gerekmez."""
    if not taban or not uzak_sha or uzak_sha == SIFIR:
        return False
    return _git('merge-base', '--is-ancestor', uzak_sha,
                taban['commit']).returncode == 0


def _tag_bulgulari(sha, fikstur):
    """Annotated tag mesajini ayni satir ayristiricisiyla tarar."""
    t = subprocess.run(['git', 'cat-file', '-t', sha], capture_output=True)
    if t.returncode != 0:
        raise Olculemedi('tag tipi okunamadi: %s' % sha[:8])
    if t.stdout.strip() != b'tag':
        return []
    g = subprocess.run(['git', 'cat-file', '-p', sha], capture_output=True)
    if g.returncode != 0:
        raise Olculemedi('tag mesaji okunamadi: %s' % sha[:8])
    try:
        metin = g.stdout.decode('utf-8')
    except UnicodeDecodeError:
        raise Olculemedi('tag mesaji UTF-8 cozulemedi: %s' % sha[:8])
    parca = metin.split('\n\n', 1)
    mesaj = parca[1] if len(parca) == 2 else ''
    bulgular = []
    for _s, _y, no, kural, imza in tara(mesaj, '(tag mesaji)', fikstur):
        bulgular.append((sha[:8], '(tag mesaji)', no, kural, imza))
    return bulgular


def push_kontrol(yerel_sha, uzak_sha, uzak_ad):
    """Yeni commit'lerdeki sirlari engelle; eski gecmisi yalniz say.

    Eski gecmis sirlari push'u kilitlemez; sayi ve kural adi basilir, deger
    asla basilmaz. Boylece mevcut tarihce temizlenmeden de ilerlenebilir.
    """
    fikstur = _fikstur()
    taban = _taban_oku()
    tag_bulgular = _tag_bulgulari(yerel_sha, fikstur)
    yeni = yeni_commitler(yerel_sha, uzak_sha, uzak_ad)
    if yeni is None:
        print('HATA: push araligi cozulemedi: %s' % yerel_sha)
        return 2

    eski = eski_commitler(uzak_sha, uzak_ad)
    if eski is None:
        print('SIR-KAPISI OLCULEMEDI — eski gecmis taranamadi')
        return 2
    if eski:
        if _taban_kapsar(taban, uzak_sha):
            sayilar = {k: n for k, n in taban['kurallar'].items() if n}
            detay = ', '.join('%s=%d' % (k, sayilar[k]) for k in sorted(sayilar))
            if detay:
                detay = ' (%s)' % detay
            print('SIR-KAPISI UYARI: eski gecmis %d commit · %d desen%s '
                  '(taban onbellegi) · deger BASILMADI'
                  % (len(eski), taban['toplam'], detay))
        else:
            eski_bulgular, eski_atlanan = _commit_bulgulari(eski, fikstur)
            if eski_atlanan:
                print('SIR-KAPISI: %d dosya taranmadi (ikili uzanti)'
                      % len(eski_atlanan))
            sayilar = _kural_sayilari(eski_bulgular)
            detay = ', '.join('%s=%d' % (k, sayilar[k])
                              for k in sorted(sayilar))
            if detay:
                detay = ' (%s)' % detay
            print('SIR-KAPISI UYARI: eski gecmis %d commit · %d desen%s · '
                  'deger BASILMADI'
                  % (len(eski), len(eski_bulgular), detay))

    yeni_commit_bulgular, yeni_atlanan = _commit_bulgulari(yeni, fikstur)
    yol_bulgular = []
    for sha in yeni:
        yollar = _git_yol_listesi(
            ['ls-tree', '-r', '-z', '--name-only', '--full-tree', sha],
            'commit agaci yollari okunamadi: %s' % sha[:8])
        for _s, etiket, no, kural, imza in _yol_bulgulari(yollar):
            yol_bulgular.append((sha[:8], etiket, no, kural, imza))
    yeni_bulgular = tag_bulgular + yeni_commit_bulgular + yol_bulgular
    if yeni_atlanan:
        print('SIR-KAPISI: %d dosya taranmadi (ikili uzanti)'
              % len(yeni_atlanan))
    if yeni_bulgular:
        _bulgu_ozeti(yeni_bulgular)
        return 1
    print('SIR-KAPISI PASS — push araligi temiz (%d yeni commit)' % len(yeni))
    return 0


def main(argv):
    cozulemedi = []
    atlanan = []
    try:
        if '--staged' in argv:
            bulgular, cozulemedi, atlanan = tarama_staged()
        elif '--tum' in argv:
            bulgular, cozulemedi, atlanan = tarama_tum()
        elif '--dosyalar' in argv:
            yol = argv[argv.index('--dosyalar') + 1:]
            if not yol:
                print('HATA: --dosyalar en az bir yol ister')
                return 2
            bulgular, cozulemedi = tarama_dosyalar(yol)
        elif '--mesaj' in argv:
            i = argv.index('--mesaj')
            if i + 1 >= len(argv):
                print('HATA: --mesaj <dosya> ister')
                return 2
            bulgular = tarama_mesaj(argv[i + 1])
            if bulgular is None:
                return 2
            if not bulgular:
                print('SIR-KAPISI PASS — mesaj temiz')
                return 0
            for _sha, yol, no, kural, _imza in bulgular:
                print('FAIL %s:%d · %s' % (yol, no, kural))
            print('SIR-KAPISI FAIL — %d bulgu · deger BASILMADI'
                  % len(bulgular))
            return 1
        elif '--aralik' in argv:
            i = argv.index('--aralik')
            if i + 1 >= len(argv):
                print('HATA: --aralik <A..B> ister')
                return 2
            sonuc = tarama_aralik(argv[i + 1])
            if sonuc is None:
                return 2
            bulgular, atlanan = sonuc
            if atlanan:
                print('SIR-KAPISI: %d dosya taranmadi (ikili uzanti)'
                      % len(atlanan))
            if not bulgular:
                print('SIR-KAPISI: aralik temiz (%s)' % argv[i + 1])
                return 0
            _bulgu_ozeti(bulgular)
            return 1
        elif '--push' in argv:
            i = argv.index('--push')
            if i + 3 >= len(argv):
                print('HATA: --push <yerel_sha> <uzak_sha> <uzak_ad> ister')
                return 2
            return push_kontrol(argv[i + 1], argv[i + 2], argv[i + 3])
        else:
            print('kullanim: --staged | --tum | --dosyalar <yollar> | '
                  '--mesaj <dosya> | --aralik <A..B> | '
                  '--push <yerel_sha> <uzak_sha> <uzak_ad>')
            return 2
    except Olculemedi as e:
        print('SIR-KAPISI OLCULEMEDI — %s' % e)
        return 2

    if atlanan:
        for yol, sebep in atlanan:
            print('ATLANDI %s · %s' % (yol, sebep))
        print('SIR-KAPISI: %d dosya taranmadi (ikili uzanti)'
              % len(atlanan))
    if cozulemedi:
        for yol, sebep in cozulemedi:
            print('OKUNAMADI %s · %s' % (yol, sebep))
        print('SIR-KAPISI OLCULEMEDI — %d dosya okunamadi/UTF-8 cozulemedi'
              % len(cozulemedi))
        return 2
    if not bulgular:
        print('SIR-KAPISI PASS — canli DSN/token/anahtar yok')
        return 0
    for _sha, yol, no, kural, _imza in bulgular:
        if no:
            print('FAIL %s:%d · %s' % (yol, no, kural))
        else:
            print('FAIL %s · %s' % (yol, kural))
    print('SIR-KAPISI FAIL — %d bulgu · deger BASILMADI' % len(bulgular))
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
