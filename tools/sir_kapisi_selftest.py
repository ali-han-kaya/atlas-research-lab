#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sir_kapisi oz-testi — kapi gercekten atesliyor mu, yoksa sus mu?

NEDEN VAR
  Bir koruma "calisiyor" demek icin once temiz girdide sessiz kaldigini, sonra
  tek bir canli desende kirmiziya dondugunu olcmek gerekir. Bu test betik,
  gercek commit, push ve git kenari vakalarini kosar; canli DSN'in ciktida
  GORUNMEDIGINI de ayrica dogrular.

KULLANIM
  python3 tools/sir_kapisi_selftest.py          # 37/37 (tam)
  python3 tools/sir_kapisi_selftest.py --kenar  # 30/30 (push vakalari haric)

CIKIS: 0 = 37/37 (tam) veya 30/30 (--kenar) gecti · 1 = en az bir vaka kirmizi
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
KAPI = KOK / 'tools' / 'sir_kapisi.py'

# Degerler PARCALI kurulur: bu dosya depoda durur ve H4 sir tarayicisi bitisik
# deseni yakalar. Parcali yazim tarayiciyi yaniltmak icin degil, gercek bir
# degerin depoya sizmamasini garantilemek icindir (fikstur oldugu gorunur).
CANLI = 'postgresql://' + 'kullanici' + ':' + 'gercekparola123' + '@host/db'
CANLI2 = ('postgresql://' + 'kullanici' + ':' + 'ikinciparola456'
          + '@host/db')
TOKEN = 'npg_' + 'A1b2C3d4E5f6'
YER = 'postgresql://' + 'NEON_KULLANICI' + ':' + 'NEON_PAROLA' + '@host/db'
MASKE = 'postgresql://' + 'USER' + ':' + '***' + '@host/db'
DOLAR_CANLI = 'postgresql://' + 'USER' + ':' + '$gercek123' + '@host/db'
# Kullanici degisken, parola GERCEK: kullanici tarafinin yer tutucu olmasi
# parolayi aklamaz; DSN canli sayilmalidir.
DOLAR_KULLANICI = 'postgresql://' + '$USER' + ':' + 'gercekparola123' + '@host/db'
DEGISKEN = 'postgresql://' + 'USER' + ':' + '$DB_PASS' + '@host/db'
SUSLU_DEGISKEN = 'postgresql://' + 'USER' + ':' + '${DB_PASS}' + '@host/db'
ADMIN_KOSELI = 'postgresql://' + 'admin' + ':' + '<parola>' + '@host/db'
TEMIZ = 'baglanti yok; bu dosyada sir yok.\n'
# Push yolu (gercek hook veya --push) kosan yedi vaka; `--kenar` 30'luk
# hizli seti bunlari cikarir.
PUSH_VAR = frozenset({
    'push eski siri uyariyla gecirir',
    'push yeni siri engeller',
    'merge commit pre-push hook ile engellenir',
    'binary push canliyi yakalar',
    'push bilinen ikiliyi sayar',
    'olculemedi eski',
    'mesaj canliyi yakalar',
})
SIFIR = '0' * 40


def _kos(komut, cwd):
    return subprocess.run(komut, cwd=str(cwd), capture_output=True, text=True)


def _yaz(yol, metin):
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(metin, encoding='utf-8')


def vaka_dosya(icerik, beklenen_rc, iz, sizinti=None):
    tmp = Path(tempfile.mkdtemp(prefix='sir_kapi_'))
    try:
        f = tmp / 'deneme.md'
        _yaz(f, icerik)
        r = _kos([sys.executable, str(KAPI), '--dosyalar', str(f)], KOK)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != beklenen_rc:
            return False, 'rc=%d (beklenen %d) · %s' % (r.returncode, beklenen_rc,
                                                        cikti.strip()[:120])
        if iz and iz not in cikti:
            return False, 'iz yok (%s) · %s' % (iz, cikti.strip()[:120])
        if sizinti and sizinti in cikti:
            return False, 'SIZINTI: deger ciktida gorundu'
        return True, 'rc=%d · %s' % (r.returncode, iz or 'temiz')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_hook(icerik, beklenen_basarili, iz=None, iddia_beklenir=False,
              mesaj='test'):
    """Gercek git commit: hook devrede mi?"""
    tmp = Path(tempfile.mkdtemp(prefix='sir_hook_'))
    try:
        depo = tmp / 'depo'
        _yaz(depo / 'tools' / 'sir_kapisi.py', KAPI.read_text(encoding='utf-8'))
        _yaz(depo / 'tools' / 'sir_desenleri.py',
             (KOK / 'tools' / 'sir_desenleri.py').read_text(encoding='utf-8'))
        # pre-commit artik kapsam ates duvarini da cagirir; fikstur bu araca
        # ve minimal bir manifeste sahip olmali, yoksa temiz commit de durur.
        _yaz(depo / 'tools' / 'yayin_kapisi.py',
             (KOK / 'tools' / 'yayin_kapisi.py').read_text(encoding='utf-8'))
        _yaz(depo / 'tools' / 'yayin_manifest.json',
             '{"schema":"ATLAS-YAYIN/v1","izinli":["deneme.md"],'
             '"yasak_yollar":["projeler/"],'
             '"yasak_uzantilar":[".pdf",".docx"]}\n')
        # Makefile + tools/iddia.py: pre-commit'in `make iddia-hizli` adimini
        # gercekten cagirdigini marker ile olc. Fiksturde tam defter yok;
        # hizli kapinin sozlesmesi iddia_selftest.py'de olculur.
        _yaz(depo / 'tools' / 'iddia.py', '# fikstur\n')
        _yaz(depo / 'Makefile',
             'iddia-hizli:\n\t@echo FAKE-IDDIA-HIZLI >> iddia.marker\n')
        for ad in ('pre-commit', 'pre-push', 'commit-msg'):
            _yaz(depo / '.githooks' / ad,
                 (KOK / '.githooks' / ad).read_text(encoding='utf-8'))
        for ad in ('pre-commit', 'pre-push', 'commit-msg'):
            os.chmod(str(depo / '.githooks' / ad), 0o755)
        ortam = dict(os.environ, GIT_TERMINAL_PROMPT='0')
        for komut in (['git', 'init', '-q'],
                      ['git', 'config', 'user.name', 'Oz Test'],
                      ['git', 'config', 'user.email', 'oztest@example.invalid'],
                      ['git', 'config', 'core.hooksPath', '.githooks']):
            r = _kos(komut, depo)
            if r.returncode != 0:
                return False, 'hazirlik: %s' % (r.stderr or r.stdout).strip()[:120]
        _yaz(depo / 'deneme.md', icerik)
        _kos(['git', 'add', 'deneme.md'], depo)
        r = subprocess.run(['git', 'commit', '-q', '-m', mesaj], cwd=str(depo),
                           capture_output=True, text=True, env=ortam)
        cikti = (r.stdout or '') + (r.stderr or '')
        basarili = r.returncode == 0
        if basarili != beklenen_basarili:
            return False, 'commit rc=%d (beklenen basarili=%s)' % (
                r.returncode, beklenen_basarili)
        if iddia_beklenir and not (depo / 'iddia.marker').is_file():
            return False, 'iddia-hizli cagrilmadi'
        if not iddia_beklenir and (depo / 'iddia.marker').is_file():
            return False, 'iddia-hizli beklenmedik sekilde cagrildi'
        if iz and iz not in cikti:
            return False, 'iz yok (%s)' % iz
        return True, 'commit rc=%d · %s' % (r.returncode, iz or 'yer tutucu gecti')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_push(yeni_sir, beklenen_basarili, iz, sizinti=None, mesaj='yeni'):
    """Gercek git push: eski sirlu gecmis engellemez, yeni sir engeller."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_push_'))
    try:
        depo = tmp / 'depo'
        uzak = tmp / 'uzak.git'
        depo.mkdir()
        r = _kos(['git', 'init', '--bare', '-q', str(uzak)], tmp)
        if r.returncode != 0:
            return False, 'uzak hazirlik: %s' % (r.stderr or r.stdout).strip()[:120]
        for komut in (['git', 'init', '-q'],
                      ['git', 'config', 'user.name', 'Oz Test'],
                      ['git', 'config', 'user.email', 'oztest@example.invalid']):
            r = _kos(komut, depo)
            if r.returncode != 0:
                return False, 'depo hazirlik: %s' % (r.stderr or r.stdout).strip()[:120]

        # Eski commit'te canli desen var; hook kurulmadan remote'a gonderilir.
        _yaz(depo / 'eski.md', CANLI)
        _kos(['git', 'add', 'eski.md'], depo)
        r = _kos(['git', 'commit', '-q', '-m', 'eski'], depo)
        if r.returncode != 0:
            return False, 'eski commit: %s' % (r.stderr or r.stdout).strip()[:120]
        _kos(['git', 'remote', 'add', 'origin', str(uzak)], depo)
        r = _kos(['git', 'push', '-q', 'origin', 'HEAD:refs/heads/main'], depo)
        if r.returncode != 0:
            return False, 'eski push: %s' % (r.stderr or r.stdout).strip()[:120]

        # Yeni dal: eski sirlu tabandan bir commit daha.
        _kos(['git', 'checkout', '-q', '-b', 'dene'], depo)
        _yaz(depo / 'yeni.md', CANLI if yeni_sir else TEMIZ)
        _kos(['git', 'add', 'yeni.md'], depo)
        r = _kos(['git', 'commit', '-q', '-m', mesaj], depo)
        if r.returncode != 0:
            return False, 'yeni commit: %s' % (r.stderr or r.stdout).strip()[:120]

        # Hook'lari simdi kur: commit'ler hazir, push korumasi devrede.
        _yaz(depo / 'tools' / 'sir_kapisi.py', KAPI.read_text(encoding='utf-8'))
        _yaz(depo / 'tools' / 'sir_desenleri.py',
             (KOK / 'tools' / 'sir_desenleri.py').read_text(encoding='utf-8'))
        for ad in ('pre-commit', 'pre-push', 'commit-msg'):
            _yaz(depo / '.githooks' / ad,
                 (KOK / '.githooks' / ad).read_text(encoding='utf-8'))
            os.chmod(str(depo / '.githooks' / ad), 0o755)
        for komut in (['git', 'config', 'core.hooksPath', '.githooks'],):
            r = _kos(komut, depo)
            if r.returncode != 0:
                return False, 'hook hazirlik: %s' % (r.stderr or r.stdout).strip()[:120]

        ortam = dict(os.environ, GIT_TERMINAL_PROMPT='0')
        r = subprocess.run(['git', 'push', 'origin', 'dene'], cwd=str(depo),
                           capture_output=True, text=True, env=ortam)
        cikti = (r.stdout or '') + (r.stderr or '')
        basarili = r.returncode == 0
        if basarili != beklenen_basarili:
            return False, 'push rc=%d (beklenen basarili=%s) · %s' % (
                r.returncode, beklenen_basarili, cikti.strip()[:160])
        if iz and iz not in cikti:
            return False, 'iz yok (%s) · %s' % (iz, cikti.strip()[:160])
        if sizinti and sizinti in cikti:
            return False, 'SIZINTI: deger ciktida gorundu'
        return True, 'push rc=%d · %s' % (r.returncode, iz)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _git(depo, *args):
    return _kos(['git'] + list(args), depo)


def _kimlik(depo):
    """Klonda global git kimligine guvenme; test hermetik olsun."""
    for komut in (['git', 'config', 'user.name', 'Oz Test'],
                  ['git', 'config', 'user.email', 'oztest@example.invalid']):
        r = _kos(komut, depo)
        if r.returncode != 0:
            raise RuntimeError((r.stderr or r.stdout).strip()[:120])


def _depo_hazir(depo, ad='main'):
    depo.mkdir(parents=True)
    r = _kos(['git', 'init', '-q', '-b', ad], depo)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[:120])
    _kimlik(depo)


def _commit(depo, mesaj):
    _git(depo, 'add', '-A')
    r = _git(depo, 'commit', '-q', '-m', mesaj)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[:120])
    return _git(depo, 'rev-parse', 'HEAD').stdout.strip()


def _git_vaka(komut, depo, iz, sizinti=None):
    """Bir git kenarini kosar; ciktiyi yalniz kural/rc ile dogrular."""
    r = _kos(komut, depo)
    cikti = (r.stdout or '') + (r.stderr or '')
    if r.returncode != 1:
        return False, 'rc=%d (beklenen 1) · %s' % (r.returncode, cikti.strip()[:160])
    if iz not in cikti:
        return False, 'iz yok (%s) · %s' % (iz, cikti.strip()[:160])
    if sizinti and sizinti in cikti:
        return False, 'SIZINTI: deger ciktida gorundu'
    return True, 'rc=1 · %s' % iz


def _kancalar_kur(depo, izinli):
    """Gercek commit/push kancalarini minimal bir fikstur deposuna kurar."""
    _yaz(depo / 'tools' / 'sir_kapisi.py',
         KAPI.read_text(encoding='utf-8'))
    _yaz(depo / 'tools' / 'sir_desenleri.py',
         (KOK / 'tools' / 'sir_desenleri.py').read_text(encoding='utf-8'))
    _yaz(depo / 'tools' / 'yayin_kapisi.py',
         (KOK / 'tools' / 'yayin_kapisi.py').read_text(encoding='utf-8'))
    _yaz(depo / 'tools' / 'yayin_manifest.json',
         json.dumps({'schema': 'ATLAS-YAYIN/v1', 'izinli': list(izinli),
                     'yasak_yollar': ['projeler/'],
                     'yasak_uzantilar': ['.pdf', '.docx']},
                    ensure_ascii=False) + '\n')
    _yaz(depo / 'tools' / 'iddia.py', '# fikstur\n')
    _yaz(depo / 'Makefile',
         'iddia-hizli:\n\t@echo FAKE-IDDIA-HIZLI >> iddia.marker\n')
    for ad in ('pre-commit', 'pre-push', 'commit-msg'):
        _yaz(depo / '.githooks' / ad,
             (KOK / '.githooks' / ad).read_text(encoding='utf-8'))
        os.chmod(str(depo / '.githooks' / ad), 0o755)
    _git(depo, 'config', 'core.hooksPath', '.githooks')


def _blob_yaz(depo, icerik='x\n'):
    r = subprocess.run(['git', 'hash-object', '-w', '--stdin'],
                       cwd=str(depo), input=icerik, capture_output=True,
                       text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError('blob yazilamadi: %s' % (r.stderr or '').strip()[:120])
    return r.stdout.strip()


def _indekse_ekle(depo, blob, yol):
    r = _git(depo, 'update-index', '--add', '--cacheinfo', '100644',
             blob, yol)
    if r.returncode != 0:
        raise RuntimeError('indekse eklenemedi (%r): %s'
                           % (yol, (r.stderr or '').strip()[:120]))


def vaka_yol_cakismasi():
    """Harf veya NFC/NFD farkiyla cakisan yollar commit/push edilemez.

    Gercek commit kancasi iki sinifi da engeller; tek yollu ve yalniz harf
    degistiren rename gecer; bypass edilmis cakisma commit'i --push'ta durur.
    """
    tmp = Path(tempfile.mkdtemp(prefix='sir_yol_'))
    try:
        ortam = dict(os.environ, GIT_TERMINAL_PROMPT='0')

        def dene(ad, yol1, yol2, onekli=False):
            depo = tmp / ad
            _depo_hazir(depo)
            if onekli:
                _git(depo, 'config', 'core.precomposeUnicode', 'false')
            _kancalar_kur(depo, [yol1, yol2])
            blob = _blob_yaz(depo)
            _indekse_ekle(depo, blob, yol1)
            _indekse_ekle(depo, blob, yol2)
            r = subprocess.run(['git', 'commit', '-q', '-m', 'cakisma'],
                               cwd=str(depo), capture_output=True, text=True,
                               env=ortam, timeout=120)
            cikti = (r.stdout or '') + (r.stderr or '')
            if r.returncode == 0 or 'yol-cakismasi' not in cikti:
                return False, '%s: commit rc=%d · %s' % (
                    ad, r.returncode, cikti.strip()[:140])
            if yol1 not in cikti or yol2 not in cikti:
                return False, '%s: iki yol da yazilmali · %s' % (
                    ad, cikti.strip()[:140])
            return True, ''

        ok, hata = dene('harf', 'README.md', 'readme.md')
        if not ok:
            return False, hata
        nfc = 'dosya-ş.md'
        nfd = unicodedata.normalize('NFD', nfc)
        ok, hata = dene('nfc', nfc, nfd, onekli=True)
        if not ok:
            return False, hata

        # Temiz tek yol ve yalniz harf degistiren rename gecmeli.
        depo = tmp / 'rename'
        _depo_hazir(depo)
        _kancalar_kur(depo, ['eski.md', 'ESKI.md'])
        blob = _blob_yaz(depo, 'temiz\n')
        _indekse_ekle(depo, blob, 'eski.md')
        r = subprocess.run(['git', 'commit', '-q', '-m', 'taban'],
                           cwd=str(depo), capture_output=True, text=True,
                           env=ortam, timeout=120)
        if r.returncode != 0:
            return False, 'temiz commit engellendi: %s' % (
                (r.stderr or r.stdout).strip()[:140])
        _git(depo, 'update-index', '--force-remove', 'eski.md')
        _indekse_ekle(depo, blob, 'ESKI.md')
        r = _kos([sys.executable, str(KAPI), '--staged'], depo)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 0 or 'yol-cakismasi' in cikti:
            return False, 'harf rename yanlis engellendi: rc=%d · %s' % (
                r.returncode, cikti.strip()[:140])

        # Kancasiz commit cakisma tasiyorsa yeni commit agacinda --push durur.
        _indekse_ekle(depo, blob, 'README.md')
        _indekse_ekle(depo, blob, 'readme.md')
        r = subprocess.run(['git', 'commit', '-q', '--no-verify',
                            '-m', 'cakisma'], cwd=str(depo),
                           capture_output=True, text=True, env=ortam,
                           timeout=120)
        if r.returncode != 0:
            return False, 'kancasiz cakisma commit kurulamadi: %s' % (
                (r.stderr or r.stdout).strip()[:140])
        base = _git(depo, 'rev-parse', 'HEAD^').stdout.strip()
        r = _kos([sys.executable, str(KAPI), '--push', 'HEAD', base,
                  'origin'], depo)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 1 or 'yol-cakismasi' not in cikti:
            return False, 'push cakismayi engellemedi: rc=%d · %s' % (
                r.returncode, cikti.strip()[:140])
        return True, 'commit engellendi: harf + NFC/NFD · rename gecti · push engelledi'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_merge():
    """Merge catismasinda yalniz merge commit'ine giren sir yakalanir."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_merge_'))
    try:
        depo = tmp / 'depo'
        _depo_hazir(depo)
        _yaz(depo / 'f.txt', 'base\n')
        base = _commit(depo, 'base')
        _git(depo, 'checkout', '-q', '-b', 'side')
        _yaz(depo / 'f.txt', 'side\n')
        _commit(depo, 'side')
        _git(depo, 'checkout', '-q', 'main')
        _yaz(depo / 'f.txt', 'main\n')
        _commit(depo, 'main')
        if _git(depo, 'merge', 'side').returncode == 0:
            return False, 'merge catismasi bekleniyordu'
        _yaz(depo / 'f.txt', CANLI + '\n')
        _commit(depo, 'merge')
        return _git_vaka([sys.executable, str(KAPI), '--aralik',
                          base + '..HEAD'], depo, 'canli-dsn',
                         sizinti='gercekparola123')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_merge_push():
    """Merge catismasinda yalniz merge commit'ine giren siri gercek pre-push hook'u engeller."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_merge_push_'))
    try:
        depo = tmp / 'depo'
        uzak = tmp / 'uzak.git'
        r = _kos(['git', 'init', '--bare', '-q', str(uzak)], tmp)
        if r.returncode != 0:
            return False, 'uzak hazirlik: %s' % (r.stderr or r.stdout).strip()[:120]
        _depo_hazir(depo)
        _yaz(depo / 'f.txt', 'base\n')
        _commit(depo, 'base')
        r = _kos(['git', 'remote', 'add', 'origin', str(uzak)], depo)
        if r.returncode != 0:
            return False, 'remote hazirlik: %s' % (r.stderr or r.stdout).strip()[:120]
        # Temiz taban hook'suz gider; merge commit'i tek yeni commit kalsin.
        r = _kos(['git', 'push', '-q', 'origin', 'main'], depo)
        if r.returncode != 0:
            return False, 'temiz taban push: %s' % (r.stderr or r.stdout).strip()[:120]

        # Ayni catisma: canli DSN yalniz merge cozumunde eklenir.
        _git(depo, 'checkout', '-q', '-b', 'side')
        _yaz(depo / 'f.txt', 'side\n')
        _commit(depo, 'side')
        _git(depo, 'checkout', '-q', 'main')
        _yaz(depo / 'f.txt', 'main\n')
        _commit(depo, 'main')
        if _git(depo, 'merge', 'side').returncode == 0:
            return False, 'merge catismasi bekleniyordu'
        _yaz(depo / 'f.txt', CANLI + '\n')
        _commit(depo, 'merge')

        # Gercek pre-push hook'u simdi kur; merge commit'ini bu hook ile gonder.
        _yaz(depo / 'tools' / 'sir_kapisi.py', KAPI.read_text(encoding='utf-8'))
        _yaz(depo / 'tools' / 'sir_desenleri.py',
             (KOK / 'tools' / 'sir_desenleri.py').read_text(encoding='utf-8'))
        for ad in ('pre-commit', 'pre-push', 'commit-msg'):
            _yaz(depo / '.githooks' / ad,
                 (KOK / '.githooks' / ad).read_text(encoding='utf-8'))
            os.chmod(str(depo / '.githooks' / ad), 0o755)
        r = _kos(['git', 'config', 'core.hooksPath', '.githooks'], depo)
        if r.returncode != 0:
            return False, 'hook hazirlik: %s' % (r.stderr or r.stdout).strip()[:120]

        ortam = dict(os.environ, GIT_TERMINAL_PROMPT='0')
        r = subprocess.run(['git', 'push', 'origin', 'main'], cwd=str(depo),
                           capture_output=True, text=True, env=ortam)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 1:
            return False, 'push rc=%d (beklenen 1)' % r.returncode
        if 'canli-dsn' not in cikti:
            return False, 'iz yok (canli-dsn) · %s' % cikti.strip()[:160]
        if 'gercekparola123' in cikti:
            return False, 'SIZINTI: deger ciktida gorundu'
        return True, 'push rc=%d · canli-dsn' % r.returncode
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_rename():
    """Yuksek benzerlikli rename'in YENI yolu staged taramada taranir."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_rename_'))
    try:
        depo = tmp / 'depo'
        _depo_hazir(depo)
        govde = '\n'.join('satir %02d' % i for i in range(1, 31)) + '\n'
        _yaz(depo / 'old.md', govde)
        _commit(depo, 'base')
        _git(depo, 'mv', 'old.md', 'new.md')
        _yaz(depo / 'new.md', govde + 'canli: ' + CANLI + '\n')
        _git(depo, 'add', 'new.md')
        durum = _git(depo, 'diff', '--cached', '-M', '--name-status').stdout
        if not durum.startswith('R'):
            return False, 'rename tespit edilmedi: %s' % durum.strip()[:80]
        return _git_vaka([sys.executable, str(KAPI), '--staged'], depo,
                         'canli-dsn', sizinti='gercekparola123')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_plus():
    """Icerigi `++` ile baslayan eklenmis satir hunk basligi sanilmaz."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_plus_'))
    try:
        depo = tmp / 'depo'
        _depo_hazir(depo)
        _yaz(depo / 'x.md', 'base\n')
        _commit(depo, 'base')
        _yaz(depo / 'x.md', 'base\n++' + CANLI + '\n')
        _commit(depo, 'plus')
        return _git_vaka([sys.executable, str(KAPI), '--aralik',
                          'HEAD^..HEAD'], depo, 'canli-dsn',
                         sizinti='gercekparola123')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_shallow():
    """Shallow clone'da yeni commit'in siri, eksik eski tarihçeye ragmen yakalanir."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_shallow_'))
    try:
        kaynak = tmp / 'kaynak'
        _depo_hazir(kaynak)
        _yaz(kaynak / 'a.md', 'temiz\n')
        _commit(kaynak, 'clean')
        depo = tmp / 'shallow'
        r = _kos(['git', 'clone', '-q', '--depth=1',
                  'file://' + str(kaynak), str(depo)], tmp)
        if r.returncode != 0:
            return False, 'clone: %s' % (r.stderr or r.stdout).strip()[:120]
        _kimlik(depo)
        _yaz(depo / 'new.md', CANLI + '\n')
        _commit(depo, 'new')
        yeni = _git(depo, 'rev-parse', 'HEAD').stdout.strip()
        return _git_vaka([sys.executable, str(KAPI), '--push', yeni,
                          SIFIR, 'origin'], depo, 'canli-dsn',
                         sizinti='gercekparola123')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_aralik_tekillestirme():
    """Ayni satir iki commit'te eklenirse TEK bulgu sayilir, iki commit gorunur.

    `--aralik` commit'leri tek tek tarar; sil + geri ekle ayni (dosya, satir,
    kural)i iki kez uretir. Ozet tekillestirmeli, ama iki commit izini de
    tasimali; canli deger yine basilmamali.
    """
    tmp = Path(tempfile.mkdtemp(prefix='sir_tekil_'))
    try:
        depo = tmp / 'depo'
        _depo_hazir(depo)
        _yaz(depo / 'f.md', 'base\n')
        base = _commit(depo, 'base')
        _yaz(depo / 'f.md', CANLI + '\n')
        ilk = _commit(depo, 'ilk')
        _git(depo, 'rm', '-q', 'f.md')
        _commit(depo, 'sil')
        _yaz(depo / 'f.md', CANLI + '\n')
        son = _commit(depo, 'yeniden')
        r = _kos([sys.executable, str(KAPI), '--aralik', base + '..HEAD'], depo)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 1:
            return False, 'rc=%d (beklenen 1) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        if cikti.count('BULGU f.md:1 · canli-dsn') != 1:
            return False, 'tek bulgu satiri yok · %s' % cikti.strip()[:160]
        if '1 eslesme' not in cikti or '1 dosya' not in cikti:
            return False, 'ozet yok · %s' % cikti.strip()[:160]
        for kisa in (ilk[:8], son[:8]):
            if kisa not in cikti:
                return False, 'commit izi yok (%s) · %s' % (kisa,
                                                           cikti.strip()[:160])
        if 'gercekparola123' in cikti:
            return False, 'SIZINTI: deger ciktida gorundu'

        # Ayni satirda iki FARKLI sır iki eslesme sayilir; deger basilMAZ.
        _yaz(depo / 'f.md', CANLI + ' ' + CANLI2 + '\n')
        _commit(depo, 'cift')
        r = _kos([sys.executable, str(KAPI), '--aralik', base + '..HEAD'], depo)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 1:
            return False, 'cift rc=%d (beklenen 1) · %s' % (
                r.returncode, cikti.strip()[:160])
        if cikti.count('BULGU f.md:1 · canli-dsn') != 2:
            return False, 'cift bulgu satiri yok · %s' % cikti.strip()[:160]
        if '2 eslesme' not in cikti or '1 dosya' not in cikti:
            return False, 'cift ozet yok · %s' % cikti.strip()[:160]
        if 'ikinciparola456' in cikti:
            return False, 'SIZINTI: ikinci deger ciktida gorundu'
        return True, 'rc=1 · ayni deger 1, farkli deger 2'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _git_sarmal(tmp, ad, arg2=None):
    """Yalniz secilen git alt komutunu (ve varsa 2. argumani) engeller."""
    gercek = shutil.which('git')
    if not gercek:
        raise RuntimeError('git bulunamadi')
    bin_yol = tmp / 'bin'
    bin_yol.mkdir()
    kosul = '[ "$1" = "%s" ]' % ad
    if arg2:
        kosul += ' && [ "$2" = "%s" ]' % arg2
    p = bin_yol / 'git'
    p.write_text('#!/bin/sh\nif %s; then\n'
                 '  echo "git %s engellendi" >&2\n  exit 1\nfi\n'
                 'exec "%s" "$@"\n' % (kosul, ad, gercek), encoding='utf-8')
    os.chmod(str(p), 0o755)
    return str(bin_yol)


def vaka_olculemedi_show():
    """git show rc!=0 PASS degil OLCULEMEDI (rc=2) olmali."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_olc_show_'))
    try:
        depo = tmp / 'depo'
        _depo_hazir(depo)
        _yaz(depo / 'a.md', 'base\n')
        _commit(depo, 'base')
        _yaz(depo / 'a.md', 'base\n' + CANLI + '\n')
        _commit(depo, 'canli')
        bin_yol = _git_sarmal(tmp, 'show')
        ortam = dict(os.environ,
                     PATH=bin_yol + os.pathsep + os.environ.get('PATH', ''))
        r = subprocess.run([sys.executable, str(KAPI), '--aralik',
                            'HEAD^..HEAD'], cwd=str(depo), capture_output=True,
                           text=True, env=ortam)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 2:
            return False, 'rc=%d (beklenen 2) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        if 'OLCULEMEDI' not in cikti:
            return False, 'OLCULEMEDI yok · %s' % cikti.strip()[:160]
        if 'gercekparola123' in cikti:
            return False, 'SIZINTI: deger ciktida gorundu'
        return True, 'rc=2 · OLCULEMEDI (git show)'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_olculemedi_diff():
    """git diff rc!=0 PASS degil OLCULEMEDI (rc=2) olmali."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_olc_diff_'))
    try:
        depo = tmp / 'depo'
        _depo_hazir(depo)
        _yaz(depo / 'a.md', 'base\n')
        _git(depo, 'add', 'a.md')
        bin_yol = _git_sarmal(tmp, 'diff')
        ortam = dict(os.environ,
                     PATH=bin_yol + os.pathsep + os.environ.get('PATH', ''))
        r = subprocess.run([sys.executable, str(KAPI), '--staged'],
                           cwd=str(depo), capture_output=True, text=True,
                           env=ortam)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 2:
            return False, 'rc=%d (beklenen 2) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        if 'OLCULEMEDI' not in cikti:
            return False, 'OLCULEMEDI yok · %s' % cikti.strip()[:160]
        return True, 'rc=2 · OLCULEMEDI (git diff)'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_olculemedi_utf8():
    """UTF-8 cozulemeyen dosya sayilir, yazilir ve rc=2 olur."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_olc_utf8_'))
    try:
        bozuk = tmp / 'bozuk.md'
        bozuk.write_bytes(b'\xff\xfe\x00bozuk')
        r = _kos([sys.executable, str(KAPI), '--dosyalar', str(bozuk)], KOK)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 2:
            return False, 'rc=%d (beklenen 2) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        if 'UTF-8' not in cikti or 'OLCULEMEDI' not in cikti:
            return False, 'UTF-8/OLCULEMEDI yok · %s' % cikti.strip()[:160]
        if str(bozuk) not in cikti:
            return False, 'dosya adi yok · %s' % cikti.strip()[:160]
        depo = tmp / 'depo'
        _depo_hazir(depo)
        (depo / 'bozuk.md').write_bytes(b'\xff\xfe\x00bozuk')
        _git(depo, 'add', 'bozuk.md')
        r2 = _kos([sys.executable, str(KAPI), '--staged'], depo)
        cikti2 = (r2.stdout or '') + (r2.stderr or '')
        if r2.returncode != 2:
            return False, 'staged rc=%d (beklenen 2) · %s' % (
                r2.returncode, cikti2.strip()[:160])
        if 'UTF-8' not in cikti2 or 'OLCULEMEDI' not in cikti2:
            return False, 'staged UTF-8/OLCULEMEDI yok · %s' % cikti2.strip()[:160]
        if 'bozuk.md' not in cikti2:
            return False, 'staged dosya adi yok · %s' % cikti2.strip()[:160]
        return True, 'rc=2 · UTF-8 dosyasi sayildi (dosyalar + staged)'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_binary_push():
    """Binary diff'in yeni blob'u taranmazsa PASS yerine bulgu/rc=2."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_bin_push_'))
    try:
        depo = tmp / 'depo'
        uzak = tmp / 'uzak.git'
        _depo_hazir(depo)
        subprocess.run(['git', 'init', '--bare', str(uzak)], capture_output=True)
        _yaz(depo / 'a.md', 'taban\n')
        _commit(depo, 'taban')
        _git(depo, 'remote', 'add', 'origin', str(uzak))
        _git(depo, 'push', 'origin', 'main')
        (depo / 'sizinti.bin').write_bytes(b'\x00' + CANLI.encode() + b'\n')
        _git(depo, 'add', 'sizinti.bin')
        _commit(depo, 'binary sizinti')
        r = _kos([sys.executable, str(KAPI), '--push', 'HEAD', '0' * 40,
                  'origin'], depo)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 1:
            return False, 'rc=%d (beklenen 1) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        if 'canli-dsn' not in cikti:
            return False, 'canli-dsn yok · %s' % cikti.strip()[:160]
        if 'gercekparola123' in cikti:
            return False, 'SIZINTI: deger ciktida gorundu'
        return True, 'rc=1 · binary diff yeni blob tarandi'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_olculemedi_eski():
    """Eski gecmis okunamazsa PASS degil OLCULEMEDI (rc=2) olmali."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_olc_eski_'))
    try:
        depo = tmp / 'depo'
        uzak = tmp / 'uzak.git'
        _depo_hazir(depo)
        subprocess.run(['git', 'init', '--bare', str(uzak)], capture_output=True)
        _yaz(depo / 'a.md', 'taban\n')
        base = _commit(depo, 'taban')
        _git(depo, 'remote', 'add', 'origin', str(uzak))
        _git(depo, 'push', 'origin', 'main')
        _yaz(depo / 'yeni.md', 'temiz\n')
        _commit(depo, 'yeni')
        bin_yol = _git_sarmal(tmp, 'rev-list', base)
        ortam = dict(os.environ,
                     PATH=bin_yol + os.pathsep + os.environ.get('PATH', ''))
        r = subprocess.run([sys.executable, str(KAPI), '--push', 'HEAD', base,
                            'origin'], cwd=str(depo), capture_output=True,
                           text=True, env=ortam)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 2:
            return False, 'rc=%d (beklenen 2) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        if 'OLCULEMEDI' not in cikti or 'eski gecmis' not in cikti:
            return False, 'OLCULEMEDI/eski gecmis yok · %s' % cikti.strip()[:160]
        return True, 'rc=2 · OLCULEMEDI (eski gecmis)'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_olculemedi_tum_dir():
    """Okunamayan dizin --tum'da sessizce gecmemeli; rc=2."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_olc_dir_'))
    kilit = tmp / 'kilit'
    try:
        kilit.mkdir()
        _yaz(kilit / 'x.md', CANLI)
        os.chmod(kilit, 0)
        r = _kos([sys.executable, str(KAPI), '--tum'], tmp)
        os.chmod(kilit, 0o700)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 2:
            return False, 'rc=%d (beklenen 2) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        if 'OLCULEMEDI' not in cikti or 'kilit' not in cikti:
            return False, 'OLCULEMEDI/dizin yok · %s' % cikti.strip()[:160]
        return True, 'rc=2 · OLCULEMEDI (dizin)'
    finally:
        try:
            os.chmod(kilit, 0o700)
        except OSError:
            pass
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_olculemedi_tum_dosya():
    """Okunamayan dosya --tum'da rc=2 ve dosya adiyla bildirilir."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_olc_dosya_'))
    gizli = tmp / 'gizli.md'
    try:
        _yaz(gizli, CANLI)
        os.chmod(gizli, 0)
        r = _kos([sys.executable, str(KAPI), '--tum'], tmp)
        os.chmod(gizli, 0o600)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 2:
            return False, 'rc=%d (beklenen 2) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        if 'OKUNAMADI' not in cikti or 'gizli.md' not in cikti:
            return False, 'OKUNAMADI/dosya yok · %s' % cikti.strip()[:160]
        return True, 'rc=2 · OKUNAMADI (dosya)'
    finally:
        try:
            os.chmod(gizli, 0o600)
        except OSError:
            pass
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_olculemedi_dosyalar():
    """--dosyalar'a verilen okunamayan yol rc=2 olmali."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_olc_dosyalar_'))
    try:
        yok = tmp / 'yok.md'
        r = _kos([sys.executable, str(KAPI), '--dosyalar', str(yok)], tmp)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 2:
            return False, 'rc=%d (beklenen 2) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        if 'OKUNAMADI' not in cikti or 'yok.md' not in cikti:
            return False, 'OKUNAMADI/yol yok · %s' % cikti.strip()[:160]
        return True, 'rc=2 · OKUNAMADI (dosyalar)'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_olculemedi_mesaj():
    """--mesaj dosyasi okunamazsa rc=2 olmali."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_olc_mesaj_'))
    try:
        yok = tmp / 'yok.md'
        r = _kos([sys.executable, str(KAPI), '--mesaj', str(yok)], tmp)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 2:
            return False, 'rc=%d (beklenen 2) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        if 'OLCULEMEDI' not in cikti:
            return False, 'OLCULEMEDI yok · %s' % cikti.strip()[:160]
        return True, 'rc=2 · OLCULEMEDI (mesaj)'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_olculemedi_staged_show():
    """--staged'te git show rc!=0 PASS degil OLCULEMEDI (rc=2) olmali."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_olc_staged_show_'))
    try:
        depo = tmp / 'depo'
        _depo_hazir(depo)
        _yaz(depo / 'a.md', 'base\n')
        _git(depo, 'add', 'a.md')
        bin_yol = _git_sarmal(tmp, 'show')
        ortam = dict(os.environ,
                     PATH=bin_yol + os.pathsep + os.environ.get('PATH', ''))
        r = subprocess.run([sys.executable, str(KAPI), '--staged'],
                           cwd=str(depo), capture_output=True, text=True,
                           env=ortam)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 2:
            return False, 'rc=%d (beklenen 2) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        if 'OLCULEMEDI' not in cikti:
            return False, 'OLCULEMEDI yok · %s' % cikti.strip()[:160]
        return True, 'rc=2 · OLCULEMEDI (staged git show)'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_staged_atlanan():
    """--staged bilinen ikiliyi atlar; sayiyi yazar, rc=0."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_staged_atla_'))
    try:
        depo = tmp / 'depo'
        _depo_hazir(depo)
        (depo / 'resim.png').write_bytes(b'\x89PNG\x00\x00')
        _git(depo, 'add', 'resim.png')
        r = _kos([sys.executable, str(KAPI), '--staged'], depo)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 0:
            return False, 'rc=%d (beklenen 0) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        if 'ATLANDI' not in cikti or '1 dosya taranmadi' not in cikti:
            return False, 'atlanan sayisi yok · %s' % cikti.strip()[:160]
        return True, 'rc=0 · staged ikili sayildi'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_aralik_atlanan():
    """--aralik bilinen ikiliyi atlar; sayiyi yazar, rc=0."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_aralik_atla_'))
    try:
        depo = tmp / 'depo'
        _depo_hazir(depo)
        _yaz(depo / 'a.md', 'temiz\n')
        base = _commit(depo, 'base')
        (depo / 'resim.png').write_bytes(b'\x89PNG\x00\x00')
        _commit(depo, 'png')
        r = _kos([sys.executable, str(KAPI), '--aralik', base + '..HEAD'], depo)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 0:
            return False, 'rc=%d (beklenen 0) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        if '1 dosya taranmadi' not in cikti:
            return False, 'atlanan sayisi yok · %s' % cikti.strip()[:160]
        return True, 'rc=0 · aralik ikili sayildi'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_push_atlanan():
    """--push bilinen ikiliyi atlar; sayiyi yazar, rc=0."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_push_atla_'))
    try:
        depo = tmp / 'depo'
        uzak = tmp / 'uzak.git'
        _depo_hazir(depo)
        subprocess.run(['git', 'init', '--bare', str(uzak)], capture_output=True)
        _yaz(depo / 'a.md', 'temiz\n')
        _commit(depo, 'base')
        _git(depo, 'remote', 'add', 'origin', str(uzak))
        _git(depo, 'push', 'origin', 'main')
        (depo / 'resim.png').write_bytes(b'\x89PNG\x00\x00')
        _commit(depo, 'png')
        r = _kos([sys.executable, str(KAPI), '--push', 'HEAD', '0' * 40,
                  'origin'], depo)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 0:
            return False, 'rc=%d (beklenen 0) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        if '1 dosya taranmadi' not in cikti:
            return False, 'atlanan sayisi yok · %s' % cikti.strip()[:160]
        return True, 'rc=0 · push ikili sayildi'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_karisik_atlanan():
    """Atlanan sayisi, okunamayan dosya varken de basilir."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_karisik_'))
    try:
        depo = tmp / 'depo'
        _depo_hazir(depo)
        (depo / 'resim.gif').write_bytes(b'GIF89a\x00')
        (depo / 'bozuk.md').write_bytes(b'\xff\xfe\x00bozuk')
        _git(depo, 'add', 'resim.gif', 'bozuk.md')
        r = _kos([sys.executable, str(KAPI), '--staged'], depo)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 2:
            return False, 'rc=%d (beklenen 2) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        if 'OKUNAMADI' not in cikti or '1 dosya taranmadi' not in cikti:
            return False, 'atlanan/OKUNAMADI yok · %s' % cikti.strip()[:160]
        return True, 'rc=2 · atlanan + OKUNAMADI'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_tum_atlanan():
    """--tum ikili uzantiyi sessizce atlamaz; sayiyi yazar."""
    tmp = Path(tempfile.mkdtemp(prefix='sir_tum_atla_'))
    try:
        (tmp / 'x.png').write_bytes(b'\x00')
        r = _kos([sys.executable, str(KAPI), '--tum'], tmp)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 0:
            return False, 'rc=%d (beklenen 0) · %s' % (r.returncode,
                                                       cikti.strip()[:160])
        if 'ATLANDI' not in cikti or '1 dosya taranmadi' not in cikti:
            return False, 'atlanan sayisi yok · %s' % cikti.strip()[:160]
        return True, 'rc=0 · 1 dosya taranmadi yazildi'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def vaka_mesaj():
    """Commit ve tag mesaji ayni satir ayristiricisiyla taranir."""
    ok, ayrinti = vaka_hook(TEMIZ, False, 'canli-dsn',
                            iddia_beklenir=True, mesaj=CANLI)
    if not ok:
        return False, 'pre-commit mesaji: %s' % ayrinti
    ok, ayrinti = vaka_push(False, False, 'canli-dsn', mesaj=CANLI)
    if not ok:
        return False, 'pre-push mesaji: %s' % ayrinti
    tmp = Path(tempfile.mkdtemp(prefix='sir_tag_mesaj_'))
    try:
        depo = tmp / 'depo'
        uzak = tmp / 'uzak.git'
        _depo_hazir(depo)
        subprocess.run(['git', 'init', '--bare', str(uzak)], capture_output=True)
        _yaz(depo / 'a.md', 'temiz\n')
        _commit(depo, 'taban')
        _git(depo, 'remote', 'add', 'origin', str(uzak))
        _git(depo, 'push', 'origin', 'main')
        _git(depo, 'tag', '-a', 'v1', '-m', CANLI)
        _yaz(depo / 'tools' / 'sir_kapisi.py',
             KAPI.read_text(encoding='utf-8'))
        _yaz(depo / 'tools' / 'sir_desenleri.py',
             (KOK / 'tools' / 'sir_desenleri.py').read_text(encoding='utf-8'))
        for ad in ('pre-commit', 'pre-push', 'commit-msg'):
            _yaz(depo / '.githooks' / ad,
                 (KOK / '.githooks' / ad).read_text(encoding='utf-8'))
            os.chmod(str(depo / '.githooks' / ad), 0o755)
        _git(depo, 'config', 'core.hooksPath', '.githooks')
        r = _kos(['git', 'push', 'origin', 'v1'], depo)
        cikti = (r.stdout or '') + (r.stderr or '')
        if r.returncode != 1:
            return False, 'tag push rc=%d (beklenen 1) · %s' % (
                r.returncode, cikti.strip()[:160])
        if 'canli-dsn' not in cikti:
            return False, 'tag canli-dsn yok · %s' % cikti.strip()[:160]
        if 'gercekparola123' in cikti:
            return False, 'SIZINTI: deger ciktida gorundu'
        return True, 'commit + tag mesaji yakalandi'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    kenar = '--kenar' in argv
    print('SIR KAPISI OZ-TESTI — canli desen kirmizi, yer tutucu sessiz%s'
          % (' (kenar)' if kenar else ''))
    vakalar = [
        ('canli DSN kirmizi', lambda: vaka_dosya(CANLI, 1, 'canli-dsn',
                                                sizinti='gercekparola123')),
        ('USER:*** kirmizi', lambda: vaka_dosya(MASKE, 1, 'canli-dsn')),
        ('$USER:<gercek parola> kirmizi',
         lambda: vaka_dosya(DOLAR_KULLANICI, 1, 'canli-dsn',
                            sizinti='gercekparola123')),
        ('$ parolali canli kirmizi',
         lambda: vaka_dosya(DOLAR_CANLI, 1, 'canli-dsn',
                            sizinti='gercek123')),
        ('USER:$DB_PASS sessiz', lambda: vaka_dosya(DEGISKEN, 0, None)),
        ('${DB_PASS} sessiz', lambda: vaka_dosya(SUSLU_DEGISKEN, 0, None)),
        ('admin:<parola> sessiz', lambda: vaka_dosya(ADMIN_KOSELI, 0, None)),
        ('npg_ token kirmizi', lambda: vaka_dosya(TOKEN, 1, 'neon-token',
                                                  sizinti=TOKEN)),
        ('yer tutucu sessiz', lambda: vaka_dosya(YER, 0, None)),
        ('temiz dosya sessiz', lambda: vaka_dosya(TEMIZ, 0, None)),
        ('hook canli commit engeller', lambda: vaka_hook(CANLI, False, 'canli-dsn')),
        ('hook yer tutucuyu gecirir',
         lambda: vaka_hook(YER, True, iddia_beklenir=True)),
        ('push eski siri uyariyla gecirir',
         lambda: vaka_push(False, True,
                           'SIR-KAPISI UYARI: eski gecmis 1 commit · 1 desen',
                           sizinti='gercekparola123')),
        ('push yeni siri engeller',
         lambda: vaka_push(True, False, 'canli-dsn',
                           sizinti='gercekparola123')),
        ('merge commit canliyi yakalar', vaka_merge),
        ('merge commit pre-push hook ile engellenir', vaka_merge_push),
        ('rename staged canliyi yakalar', vaka_rename),
        ('yol cakismasi commit engeller', vaka_yol_cakismasi),
        ('++ icerik satiri canliyi yakalar', vaka_plus),
        ('shallow clone yeni siri yakalar', vaka_shallow),
        ('--aralik tekillestirir', vaka_aralik_tekillestirme),
        ('olculemedi show', vaka_olculemedi_show),
        ('olculemedi diff', vaka_olculemedi_diff),
        ('olculemedi utf8', vaka_olculemedi_utf8),
        ('olculemedi tum dir', vaka_olculemedi_tum_dir),
        ('olculemedi tum dosya', vaka_olculemedi_tum_dosya),
        ('olculemedi dosyalar', vaka_olculemedi_dosyalar),
        ('olculemedi mesaj', vaka_olculemedi_mesaj),
        ('olculemedi staged show', vaka_olculemedi_staged_show),
        ('karisik atlanan sayilir', vaka_karisik_atlanan),
        ('staged ikili sayilir', vaka_staged_atlanan),
        ('aralik ikili sayilir', vaka_aralik_atlanan),
        ('push bilinen ikiliyi sayar', vaka_push_atlanan),
        ('binary push canliyi yakalar', vaka_binary_push),
        ('olculemedi eski', vaka_olculemedi_eski),
        ('tum atlanan sayilir', vaka_tum_atlanan),
        ('mesaj canliyi yakalar', vaka_mesaj),
    ]
    if kenar:
        # Push vakalari gercek `git push` kosar; mutasyon hedefi 30 vakalik
        # hizli seti kullanir (37 - 7 push).
        vakalar = [v for v in vakalar if v[0] not in PUSH_VAR]
    gecen = 0
    for ad, fn in vakalar:
        try:
            ok, ayrinti = fn()
        except Exception as e:  # noqa: BLE001 - test kosucusu hatayi yutmaz, raporlar
            ok, ayrinti = False, 'ISTISNA: %s' % e
        gecen += 1 if ok else 0
        print('  %-28s %-4s %s' % (ad, 'PASS' if ok else 'FAIL', ayrinti))
    print()
    if gecen == len(vakalar):
        print('SIR KAPISI OZ-TEST: %d/%d gecti' % (gecen, len(vakalar)))
        return 0
    print('SIR KAPISI OZ-TEST: FAIL — %d/%d' % (gecen, len(vakalar)))
    return 1


if __name__ == '__main__':
    sys.exit(main())
