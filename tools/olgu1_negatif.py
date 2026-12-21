#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OLG-1 NEGATIF KONTROL — bozuk kanitin kapida yandigini ana agaci kirletmeden olc.

Her kosu ana agacin HEAD'inden gecici bir git klonu uretir ve yedi sozlesmeyi
siralar:

  1. temiz taban: `olgu_lint` rc=0 ve `OLGU-LINT PASS` — kapi gercekten acik,
  2. `OLGULAR/v2` makine blogundan `kamu_kaniti` alani silinir; `olgu_lint`
     rc=1 ve `FAIL OLGU-02 SEMA_GECERSIZ ... alan:kamu_kaniti ... YOK` basar,
  3. sema `OLGULAR/v1` yapilir; `olgu_lint` rc=1 ve `FAIL OLGU-02
     SEMA_GECERSIZ ... OLGULAR/v2 ... OLGULAR/v1` basar,
  4. `attestation.json` silinir; `olgu_lint` rc=1 ve `FAIL OLGU-04 KANIT_YOK`
     basar; tarihsel commit fallback'ine dusmez,
  5. `attestation.json` commit alani var olmayan bir SHA'ya bozulur; `olgu_lint`
     rc=1 ve `FAIL OLGU-04 KANIT_GECERSIZ ... COMMIT_YOK` basar,
  6. `atlas_selftest --sessiz` rc=1, `OZ-TEST: 145/146 gecti` ve kalan tek
     kimlik `OLG-1` olur,
  7. ana agacin git durumu, HEAD'i ve attestation hash'i degismez.

Klonda `atlas_selftest`in butun kalemleri kosar; boylece kontrol yalniz
`olgu_lint`in kirmizisini degil, genis paketin 145/146 verdigini de olcer.
Temiz taban kiriksa negatif kontrole gecilmez: bozuk kopyada alinan kirmizi
kanit sayilmaz.

Kullanim: python3 tools/olgu1_negatif.py
Yerel agacta public-only isaretlerinin hicbiri yoksa batarya ATLANDI (rc=0);
public kaniti olmayan bir agacta negatif kontrol kurulumu anlamsizdir.
CIKIS: 0 = yedi sozlesme de tuttu (sekiz kontrol) veya yerel agacta atlandi ·
       1 = sapma veya kurulum hatasi
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
_ATLAS_SCRIPTS = KOK / "ATLAS_SABLONLAR" / "scripts"
if str(_ATLAS_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_ATLAS_SCRIPTS))
try:
    import atlas_profil  # noqa: E402
except ImportError:
    print("OLG-1 NEGATIF KONTROL: FAIL — atlas_profil.py bulunamadi")
    sys.exit(1)
ATTESTATION = "attestation.json"
SOZLESME = "tools/kapi_davranis_sozlesmesi.json"
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
OZET_RE = re.compile(r"^OZ-TEST:\s*(\d+)/(\d+)\s+gecti\s*$", re.MULTILINE)
KALDI_RE = re.compile(r"^\s*KALDI\s+([^\s:]+)\s*:", re.MULTILINE)
JSON_BLOK = re.compile(r"(?P<ac>```json\s*\n)(?P<json>.*?)(?P<kapa>\n```)",
                       re.DOTALL)


def kos(komut, cwd, timeout, env=None):
    """Alt sureci kos; (sonuc, hata_metni) dondur."""
    try:
        return subprocess.run(komut, cwd=str(cwd), capture_output=True,
                              text=True, timeout=timeout, env=env), None
    except (OSError, subprocess.SubprocessError) as exc:
        return None, "%s: %s" % (type(exc).__name__, exc)


def cikti(sonuc):
    if sonuc is None:
        return ""
    return (sonuc.stdout or "") + (sonuc.stderr or "")


def git(kok, *args, timeout=120):
    return kos(["git", "-C", str(kok), *args], KOK, timeout)


def rev(kok, *args):
    sonuc, _ = git(kok, *args)
    if sonuc is None or sonuc.returncode != 0:
        return None
    return sonuc.stdout.strip()


def sha256(yol):
    try:
        return hashlib.sha256(yol.read_bytes()).hexdigest()
    except OSError:
        return None


def durum(kok):
    return rev(kok, "status", "--porcelain", "--untracked-files=all")


def olgular_degistir(yol, degistir):
    """OLGULAR.md makine blogunu JSON olarak degistir; bicimi koru."""
    metin = yol.read_text(encoding="utf-8")
    eslesme = JSON_BLOK.search(metin)
    if eslesme is None:
        raise RuntimeError("OLGULAR.md tek JSON blogu bulunamadi")
    veri = json.loads(eslesme.group("json"))
    if not isinstance(veri, dict):
        raise RuntimeError("OLGULAR.md JSON blogu nesne degil")
    degistir(veri)
    yeni = json.dumps(veri, ensure_ascii=False, indent=2)
    yol.write_text(metin[:eslesme.start("json")] + yeni
                   + metin[eslesme.end("json"):], encoding="utf-8")


def bozuk_commit(klon, eski):
    """Var olmayan, bicimce gecerli bir commit SHA'si uret; yoksa None."""
    for ilk in "0123456789abcdef":
        aday = ilk + eski[1:]
        if aday == eski:
            continue
        sonuc, _ = git(klon, "cat-file", "-e", aday + "^{commit}", timeout=60)
        if sonuc is None or sonuc.returncode != 0:
            return aday
    return None


def senaryo(gecici, head, bekle):
    klon = gecici / "agac"
    sonuc, hata = kos(
        ["git", "clone", "--quiet", "--no-hardlinks", "--no-checkout",
         str(KOK), str(klon)], gecici, 300)
    if sonuc is None or sonuc.returncode != 0:
        raise RuntimeError("gecici klon olusturulamadi: "
                           + (cikti(sonuc) or hata or "rc yok"))
    sonuc, hata = kos(["git", "-C", str(klon), "checkout", "--quiet",
                       "--detach", head], gecici, 120)
    if sonuc is None or sonuc.returncode != 0:
        raise RuntimeError("klonda HEAD checkout edilemedi: "
                           + (cikti(sonuc) or hata or "rc yok"))
    bekle(
        "gecici klon ana HEAD'de temiz",
        rev(klon, "rev-parse", "HEAD") == head and durum(klon) == "",
        "HEAD=%r durum=%r" % (rev(klon, "rev-parse", "HEAD"), durum(klon)),
    )

    try:
        sozlesme = json.loads(
            (klon / SOZLESME).read_text(encoding="utf-8"))
        fiksturler = {f["id"]: f for f in sozlesme["fiksturler"]}
    except (OSError, UnicodeError, KeyError, TypeError,
            json.JSONDecodeError) as exc:
        raise RuntimeError("klonda davranis sozlesmesi okunamadi: %s"
                           % type(exc).__name__)
    kullanilan = set()

    def beklenti(vid):
        eslesme = fiksturler.get(vid)
        if eslesme is None:
            raise RuntimeError("sozlesmede fikstur yok: %s" % vid)
        if eslesme.get("kapi") != "olgu_lint":
            raise RuntimeError("fikstur kapi alani yanlis: %s" % vid)
        kullanilan.add(vid)
        return eslesme

    lint = klon / "ATLAS_SABLONLAR" / "scripts" / "olgu_lint.py"
    selftest = klon / "ATLAS_SABLONLAR" / "scripts" / "atlas_selftest.py"
    katalog = klon / "tools" / "model_katalog.json"
    for yol in (lint, selftest, katalog):
        if not yol.is_file():
            raise RuntimeError("klonda arac/katalog yok: %s" % yol)
    # `make dogrula` T1 de ayni sabit katalogu enjekte eder. Enjekte edilmezse
    # runner'da ~/.cache/opencode/models.json yok diye MOD-1/MOD-2 de duser ve
    # 145/146 yerine 143/146 olur; bu, OLG-1 negatif kontrolunu bozar.
    ortam = dict(os.environ, ATLAS_MODEL_KATALOG=str(katalog))

    sonuc, hata = kos([sys.executable, str(lint)], klon, 180)
    temiz_cikti = cikti(sonuc)
    bekle(
        "temiz taban: olgu_lint rc=0 · OLGU-LINT PASS",
        sonuc is not None and sonuc.returncode == 0
        and "OLGU-LINT PASS" in temiz_cikti,
        hata or temiz_cikti,
    )
    if sonuc is None or sonuc.returncode != 0:
        raise RuntimeError("temiz taban kirik; negatif kontrol anlamsiz")

    # Sema kapisi, attestation kapisindan once kosar. Iki sentetik girdi de
    # OLGU-02 ile durmali; aksi halde v1/eksik alan sessizce kabul edilir.
    olgular = klon / "docs" / "OLGULAR.md"
    if not olgular.is_file():
        raise RuntimeError("klonda docs/OLGULAR.md yok")
    asil_olgular = olgular.read_text(encoding="utf-8")
    sema_vakalari = (
        ("OLGU-02-kamu-kaniti", "kamu_kaniti yok",
         lambda v: v.pop("kamu_kaniti", None),
         ("alan:kamu_kaniti", "bulunan=YOK")),
        ("OLGU-02-semav1", "OLGULAR/v1",
         lambda v: v.__setitem__("schema", "OLGULAR/v1"),
         ("beklenen=OLGULAR/v2", "bulunan=OLGULAR/v1")),
    )
    for vid, ad, degistir, parcalar in sema_vakalari:
        eslesme = beklenti(vid)
        kod = eslesme["fail_kodu"]
        try:
            olgular_degistir(olgular, degistir)
            sonuc, hata = kos([sys.executable, str(lint)], klon, 180)
            sema_cikti = cikti(sonuc)
            # Beklenen disinda ikinci bir FAIL satiri olmamali: aksi halde
            # test, sema kapisini degil baska bir hatayi yesil sayabilir.
            fail_satirlari = [s for s in sema_cikti.splitlines()
                              if s.startswith("FAIL ")]
            bekle(
                "%s: rc=%d · yalniz %s SEMA_GECERSIZ · %s"
                % (ad, eslesme["rc"], kod, " · ".join(parcalar)),
                sonuc is not None and sonuc.returncode == eslesme["rc"]
                and len(fail_satirlari) == 1
                and fail_satirlari[0].startswith(
                    "FAIL %s SEMA_GECERSIZ" % kod)
                and all(p in sema_cikti for p in parcalar),
                hata or sema_cikti,
            )
        finally:
            olgular.write_text(asil_olgular, encoding="utf-8")

    attest = klon / ATTESTATION
    try:
        yedek = attest.read_bytes()
        attest.unlink()
    except OSError as exc:
        raise RuntimeError("klonda attestation silinemedi: %s"
                           % type(exc).__name__)
    sonuc, hata = kos([sys.executable, str(lint)], klon, 180)
    yok_cikti = cikti(sonuc)
    yok_beklenen = beklenti("OLGU-04-kanit-yok")
    bekle(
        "attestation yok: rc=%d · %s KANIT_YOK · tarihsel fallback yok"
        % (yok_beklenen["rc"], yok_beklenen["fail_kodu"]),
        sonuc is not None and sonuc.returncode == yok_beklenen["rc"]
        and "FAIL %s KANIT_YOK" % yok_beklenen["fail_kodu"] in yok_cikti
        and "COMMIT_ATA_DEGIL" not in yok_cikti
        and "COMMIT_DOGRULANAMADI" not in yok_cikti,
        hata or yok_cikti,
    )
    try:
        attest.write_bytes(yedek)
        veri = json.loads(attest.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("klonda attestation geri yuklenemedi: %s"
                           % type(exc).__name__)
    eski = veri.get("commit") if isinstance(veri, dict) else None
    if not isinstance(eski, str) or not COMMIT_RE.fullmatch(eski):
        raise RuntimeError("attestation commit bicimi gecersiz: %r" % eski)
    yeni = bozuk_commit(klon, eski)
    if yeni is None:
        raise RuntimeError("var olmayan commit adayi uretilemedi")
    veri["commit"] = yeni
    attest.write_text(
        json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("  bilgi: attestation commit %s -> %s" % (eski, yeni))

    sonuc, hata = kos([sys.executable, str(lint)], klon, 180)
    bozuk_cikti = cikti(sonuc)
    bozuk_beklenen = beklenti("OLGU-04-commit-yok")
    bekle(
        "bozuk commit: olgu_lint rc=%d · %s KANIT_GECERSIZ · COMMIT_YOK"
        % (bozuk_beklenen["rc"], bozuk_beklenen["fail_kodu"]),
        sonuc is not None and sonuc.returncode == bozuk_beklenen["rc"]
        and "FAIL %s KANIT_GECERSIZ" % bozuk_beklenen["fail_kodu"]
        in bozuk_cikti
        and "COMMIT_YOK" in bozuk_cikti,
        hata or bozuk_cikti,
    )

    eksik = sorted(
        vid for vid, f in fiksturler.items()
        if f.get("kapi") == "olgu_lint" and vid not in kullanilan)
    if eksik:
        raise RuntimeError("sozlesmedeki OLGU fiksturleri ateslenmedi: "
                           + ", ".join(eksik))

    sonuc, hata = kos([sys.executable, str(selftest), "--sessiz"], klon, 900,
                      env=ortam)
    atlas_cikti = cikti(sonuc)
    ozetler = OZET_RE.findall(atlas_cikti)
    ozet = (int(ozetler[-1][0]), int(ozetler[-1][1])) if ozetler else None
    kalan = sorted(set(KALDI_RE.findall(atlas_cikti)))
    bekle(
        "atlas_selftest rc=1 · OZ-TEST: 145/146 gecti · kalan yalniz OLG-1",
        sonuc is not None and sonuc.returncode == 1
        and ozet == (145, 146) and kalan == ["OLG-1"],
        "%s\nrc=%s ozet=%s kalan=%s\n%s" % (
            hata or "", None if sonuc is None else sonuc.returncode,
            ozet, kalan, atlas_cikti,
        ),
    )


def main():
    if not atlas_profil.kamu_agaci(KOK):
        print("OLG-1 NEGATIF KONTROL: ATLANDI — yerel agac (public-only batarya)")
        return 0

    hatalar = []
    toplam = 0

    def bekle(ad, gecti, ayrinti=""):
        nonlocal toplam
        toplam += 1
        if gecti:
            print("PASS " + ad)
            return
        print("KALDI " + ad)
        if ayrinti:
            for satir in str(ayrinti).strip().splitlines()[-14:]:
                print("  | " + satir)
        hatalar.append(ad)

    attest_yolu = KOK / ATTESTATION
    head_once = rev(KOK, "rev-parse", "HEAD")
    durum_once = durum(KOK)
    attest_once = sha256(attest_yolu) if attest_yolu.is_file() else None
    if head_once is None or durum_once is None or attest_once is None:
        print("KALDI kurulum: ana agac/attestation okunamadi")
        print("\nOLG-1 NEGATIF KONTROL: FAIL — 0/0")
        return 1

    try:
        with tempfile.TemporaryDirectory(prefix="olgu1-negatif-") as gecici:
            try:
                senaryo(Path(gecici), head_once, bekle)
            except RuntimeError as exc:
                bekle("senaryo tamamlandi", False, str(exc))
    finally:
        head_sonra = rev(KOK, "rev-parse", "HEAD")
        durum_sonra = durum(KOK)
        attest_sonra = sha256(attest_yolu) if attest_yolu.is_file() else None
        bekle(
            "ana agac degismedi (HEAD/status/attestation)",
            head_sonra == head_once and durum_sonra == durum_once
            and attest_sonra == attest_once,
            "HEAD %r -> %r\nstatus %r -> %r\nattestation %r -> %r" % (
                head_once, head_sonra, durum_once, durum_sonra,
                attest_once, attest_sonra,
            ),
        )

    if hatalar:
        print("\nOLG-1 NEGATIF KONTROL: FAIL — %d/%d" % (len(hatalar), toplam))
        return 1
    print("\nOLG-1 NEGATIF KONTROL: PASS — %d/%d · ana agac degismedi"
          % (toplam, toplam))
    return 0


if __name__ == "__main__":
    sys.exit(main())
