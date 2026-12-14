#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kapi_sozlesmesi_selftest.py — ATLAS-KAPI-CIKTI/v1 sözleşme testleri.

Vakalar:
  * şema dosyası geçerli Draft 2020-12 şemasıdır;
  * üretilen zarf şemayı geçer;
  * sürüm, zorunlu alan, kapalı nesne, yinelenen kimlik, sayaç ve hüküm
    çelişkileri fail-closed reddedilir;
  * `sec()` yalnız bildirilen kontrol kimliğini okur;
  * `kapsam.py --json` gerçek çıktısı sözleşmeyi geçer.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
if str(KOK) not in sys.path:
    sys.path.insert(0, str(KOK))
if str(KOK / "tools") not in sys.path:
    sys.path.insert(0, str(KOK / "tools"))

import kapi_cikti  # noqa: E402


def _gecerli():
    return kapi_cikti.uret("test", [
        kapi_cikti.kontrol("K-1", "birinci kontrol", "PASS", deger="7/7",
                           ham="test K-1 PASS 7/7"),
        kapi_cikti.kontrol("K-2", "ikinci kontrol", "PASS", deger="3",
                           ham="test K-2 PASS 3"),
    ])


def _bekle(ad, kosul, ayrinti=""):
    if kosul:
        print("PASS  " + ad)
        return True
    print("FAIL  " + ad + ((" :: " + ayrinti) if ayrinti else ""))
    return False


def main():
    hatalar = []
    toplam = 0

    def kontrol(ad, kosul, ayrinti=""):
        nonlocal toplam
        toplam += 1
        if not _bekle(ad, kosul, ayrinti):
            hatalar.append(ad)

    from jsonschema import Draft202012Validator
    sema = json.loads(kapi_cikti.SEMA_YOLU.read_text(encoding="utf-8"))
    try:
        Draft202012Validator.check_schema(sema)
        gecerli_sema = True
    except Exception as e:
        gecerli_sema = False
        sema_hata = str(e)
    kontrol("sema gecerli Draft 2020-12", gecerli_sema,
            "" if gecerli_sema else sema_hata)

    v = _gecerli()
    try:
        kapi_cikti.dogrula(v)
        gecerli = True
    except Exception as e:
        gecerli = False
        hata = str(e)
    kontrol("uretilen zarf semayi gecer", gecerli, "" if gecerli else hata)

    def reddet(ad, mutasyon):
        """Bozuk zarf Sözleşme hatasıyla reddedilmeli; başka tip kabul değil."""
        x = _gecerli()
        mutasyon(x)
        reddedildi = False
        ayrinti = "bozuk zarf kabul edildi"
        try:
            kapi_cikti.dogrula(x)
        except kapi_cikti.SozlesmeHatasi:
            reddedildi = True
            ayrinti = ""
        except Exception as e:  # pragma: no cover - beklenmeyen tip
            ayrinti = "beklenmeyen tip %s: %s" % (type(e).__name__, e)
        kontrol(ad, reddedildi, ayrinti)

    reddet("surum uyusmazligi reddedilir", lambda x: x.update(surum="2.0.0"))
    reddet("zorunlu kontroller alani reddedilir", lambda x: x.pop("kontroller"))
    reddet("bilinmeyen kok alani reddedilir", lambda x: x.update(fazla=1))
    reddet("bilinmeyen kontrol alani reddedilir",
           lambda x: x["kontroller"][0].update(fazla=1))
    reddet("yinelenen kontrol kimligi reddedilir",
           lambda x: x["kontroller"][1].update(id="K-1"))
    reddet("sayaç celiskisi reddedilir",
           lambda x: x["sayilar"].update(gecti=1))
    reddet("PASS + rc=1 celiskisi reddedilir", lambda x: x.update(rc=1))
    reddet("FAIL + rc=0 celiskisi reddedilir",
           lambda x: x.update(hukum="FAIL"))

    try:
        deger = kapi_cikti.sec(v, "K-1")
        sec_ok = deger == "7/7"
    except Exception as e:
        sec_ok = False
        sec_hata = str(e)
    kontrol("sec() kontrol kimliginden deger okur", sec_ok,
            "" if sec_ok else globals().get("sec_hata", ""))

    try:
        kapi_cikti.sec(v, "YOK")
        yok_red = False
    except kapi_cikti.SozlesmeHatasi:
        yok_red = True
    kontrol("sec() bilinmeyen kimlikte fail-closed", yok_red)

    # Zarf stdout'ta oldugu surece stderr gurultusu okumayi bozmamali. CI'da
    # Python 3.12 bir SyntaxWarning'i stderr'e yazdi ve birlesik metin okununca
    # "Extra data" hatasi verdi; tuketici yalniz stdout'u gormeli.
    import iddia
    zarf = kapi_cikti.yaz(_gecerli())
    gercek_kos = iddia.komut_kos
    iddia.komut_kos = lambda argv, onbellek: (
        0, zarf + "WARNING: gurultu\n", zarf)
    try:
        kayit = {"komut": ["sahte"], "beklenen": "7/7",
                 "kapi": {"kontrol": "K-1"}}
        gecti, deger, _ayrinti, _ham, _rc = iddia._taze_kapi(kayit, {})
        gurultu_ok = bool(gecti) and deger == "7/7"
        gurultu_hata = "" if gurultu_ok else "%r/%r" % (gecti, deger)
    finally:
        iddia.komut_kos = gercek_kos
    kontrol("stderr gurultusu zarfi bozmaz", gurultu_ok, gurultu_hata)

    # Davranis sozlesmesi: sabit fiksturlerin beklenen FAIL kodu, rc ve izi
    # SURUM.md ile ayni surumde kayitli olmali. Boylece kapi bekcesi degisince
    # once sozlesme, sonra tuketici testler kirmizi olur; sessiz gevşeme yok.
    davranis_sema_yolu = KOK / "schemas" / "atlas-kapi-davranis.schema.json"
    davranis_yolu = KOK / "tools" / "kapi_davranis_sozlesmesi.json"
    # Icerik hash'i, surum alani degismeden yapilan sessiz fikstur/kod
    # duzenlemesini de kirmizi yapar. Sozlesme bilincli degisirse bu pin ve
    # SURUM.md birlikte guncellenir.
    davranis_sha256 = (
        "0093959abddf8d24e82737c2418441384d34bf99d400adb1b03a2369b86257e4")
    try:
        davranis_sema = json.loads(
            davranis_sema_yolu.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(davranis_sema)
        davranis_sema_ok = True
        davranis_sema_hata = ""
    except Exception as e:
        davranis_sema = None
        davranis_sema_ok = False
        davranis_sema_hata = "%s: %s" % (type(e).__name__, e)
    kontrol("davranis semasi gecerli Draft 2020-12", davranis_sema_ok,
            davranis_sema_hata)

    try:
        davranis = json.loads(davranis_yolu.read_text(encoding="utf-8"))
        Draft202012Validator(davranis_sema).validate(davranis)
        davranis_ok = True
        davranis_hata = ""
    except Exception as e:
        davranis = None
        davranis_ok = False
        davranis_hata = "%s: %s" % (type(e).__name__, e)
    kontrol("davranis sozlesmesi semayi gecer", davranis_ok, davranis_hata)

    try:
        surum_metni = (KOK / "SURUM.md").read_text(encoding="utf-8")
        surum_eslesme = re.search(
            r"^Sürüm:\s*(v[0-9]+\.[0-9]+\.[0-9]+)\b", surum_metni,
            re.MULTILINE)
        surum_degeri = surum_eslesme.group(1) if surum_eslesme else None
        sozlesme_surum = davranis["surum"] if davranis else None
        surum_ok = bool(surum_degeri) and sozlesme_surum == surum_degeri
        surum_hata = "SURUM=%r sozlesme=%r" % (surum_degeri, sozlesme_surum)
    except Exception as e:
        surum_ok = False
        surum_hata = "%s: %s" % (type(e).__name__, e)
    kontrol("davranis sozlesmesi surumu SURUM.md ile ayni", surum_ok,
            "" if surum_ok else surum_hata)

    try:
        gercek_sha256 = hashlib.sha256(davranis_yolu.read_bytes()).hexdigest()
        hash_ok = gercek_sha256 == davranis_sha256
        hash_hata = "beklenen=%s bulunan=%s" % (davranis_sha256,
                                                gercek_sha256)
    except Exception as e:
        hash_ok = False
        hash_hata = "%s: %s" % (type(e).__name__, e)
    kontrol("davranis sozlesmesi icerik hash'i pinli", hash_ok,
            "" if hash_ok else hash_hata)

    try:
        fiksturler = davranis["fiksturler"] if davranis else []
        kimlikler = [f["id"] for f in fiksturler]
        kapsam_adlari = set(davranis["kapsam"]) if davranis else set()
        kapi_adlari = {f["kapi"] for f in fiksturler}
        gerekli = {
            "KANIT-00-attestation-yok", "KANIT-00-bozuk-json",
            "KANIT-01-sema", "KANIT-02-commit-yok",
            "KANIT-02-ata-degil", "KANIT-02-tree-uyusmaz",
            "KANIT-03-dosya-hash", "KANIT-04-dosya-sayisi",
            "KANIT-04-agac-ozeti", "KANIT-05-agac-suruklendi",
            "KANIT-06-agac-kirli", "OLGU-02-kamu-kaniti",
            "OLGU-02-semav1", "OLGU-04-kanit-yok",
            "OLGU-04-commit-yok", "PAKET-00-makbuz", "PAKET-01-sema",
            "PAKET-03-manifest", "PAKET-05-komut-bulgu",
            "PAKET-05-log", "PAKET-06-ust-bulgu",
        }
        yapi_ok = (
            len(kimlikler) == len(set(kimlikler))
            and gerekli <= set(kimlikler)
            and kapsam_adlari == kapi_adlari
            and kapi_adlari == set(
                ["kanit_dogrula", "olgu_lint", "kanit_paketi_dogrula"])
        )
        yapi_hata = ("kimlik=%d tekil=%d kapsam=%r kapi=%r eksik=%r"
                     % (len(kimlikler), len(set(kimlikler)),
                        kapsam_adlari, kapi_adlari,
                        sorted(gerekli - set(kimlikler))))
    except Exception as e:
        yapi_ok = False
        yapi_hata = "%s: %s" % (type(e).__name__, e)
    kontrol("davranis sozlesmesi kapsami ve fikstur kimlikleri tam", yapi_ok,
            "" if yapi_ok else yapi_hata)

    try:
        on_ek = {
            "kanit_dogrula": "KANIT",
            "olgu_lint": "OLGU",
            "kanit_paketi_dogrula": "PAKET",
        }
        kod_ok = all(
            f["fail_kodu"].split("-", 1)[0] == on_ek[f["kapi"]]
            and f["rc"] in (1, 2)
            for f in (davranis["fiksturler"] if davranis else [])
        )
        tuketici_yollari = {
            "kanit_dogrula": KOK / "tools" / "kanit_negatif.py",
            "olgu_lint": KOK / "tools" / "olgu1_negatif.py",
            "kanit_paketi_dogrula": KOK / "tools" / "kanit_paketi_selftest.py",
        }
        tuketici_ok = all(
            yol.is_file()
            and davranis_yolu.name in yol.read_text(encoding="utf-8")
            for yol in tuketici_yollari.values()
        )
        bag_ok = kod_ok and tuketici_ok
        bag_hata = "kod_ok=%r tuketici_ok=%r" % (kod_ok, tuketici_ok)
    except Exception as e:
        bag_ok = False
        bag_hata = "%s: %s" % (type(e).__name__, e)
    kontrol("davranis sozlesmesi kodlarini tuketici testler okur", bag_ok,
            "" if bag_ok else bag_hata)

    kapsam = subprocess.run(
        [sys.executable, str(KOK / "tools" / "kapsam.py"), "--json"],
        cwd=str(KOK), capture_output=True, text=True, timeout=120)
    try:
        k = kapi_cikti.oku(kapsam.stdout)
        # 2026-12-13 canli olcum: kapsam 120/120 dogrulanan, 1 olu kimlik,
        # 1 referans, 2 kapsam disi. Sabit pin, canli sayi degisince kirmizi olur.
        kapsam_ok = (kapsam.returncode == 0 and k["kapi"] == "kapsam"
                     and kapi_cikti.sec(k, "KAPSAM.toplam_dogrulanan") == "120")
        kapsam_hata = "" if kapsam_ok else kapsam.stderr.strip()[:300]
    except Exception as e:
        kapsam_ok = False
        kapsam_hata = "%s: %s" % (type(e).__name__, e)
    kontrol("kapsam --json gercek cikti sozlesmeyi gecer", kapsam_ok,
            kapsam_hata)

    if hatalar:
        print("\nKAPI SOZLESME TEST: FAIL — %d/%d" % (len(hatalar), toplam))
        return 1
    print("\nKAPI SOZLESME TEST: PASS — %d/%d" % (toplam, toplam))
    return 0


if __name__ == "__main__":
    sys.exit(main())
