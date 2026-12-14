#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""makbuz.py — tek sayfalik dogrulama makbuzu (MAKBUZ.md) uret ve denetle.

Makbuz yalniz ayni `kanit-paketi/` kosusundaki kanitlardan uretilir:

  sonuc.json       commit/tree, komut rc/sure/ham satir baglari
  attestation.json ortam parmak izi
  makbuz.json      komut argv/rc/ham satir/log hash baglari
  komutlar/*.txt   ham stdout/stderr; iddia tablosu buradan okunur

Dosya elle yazilmaz. `--kontrol` bayt bayt yeniden uretir ve karsilastirir;
tek bir elle eklenen satir veya eski iddia satiri makbuzu kirmizi yapar.

Kullanim:
  python3 tools/makbuz.py --yaz
  python3 tools/makbuz.py --kontrol
  python3 tools/makbuz.py --paket /tmp/paket --kontrol
  python3 tools/makbuz.py --calistirma --girdi makale=../dis/makale.md \
      --cikti dis-makbuz.json
  python3 tools/makbuz.py --calistirma-dogrula dis-makbuz.json

CIKIS: 0 = makbuz guncel · 1 = makbuz yok/farkli · 2 = kullanim hatasi
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
MAKBUZ_MD = "MAKBUZ.md"
SONUC = "sonuc.json"
ATTESTATION = "attestation.json"
MAKBUZ_JSON = "makbuz.json"
SEMA_SONUC = "ATLAS-DOGRULAMA/v1"
SEMA_MAKBUZ = "ATLAS-MAKBUZ/v1"
CALISTIRMA_SEMA = "ATLAS-CALISTIRMA-MAKBUZU/v1"
CALISTIRMA_SEMA_YOLU = KOK / "schemas" / "atlas-calistirma-makbuzu.schema.json"
CALISTIRMA_ICERIK = "yalniz-hash"
AZAMI_SATIR = 48
AZAMI_GENISLIK = 220


def _json(yol):
    try:
        return json.loads(Path(yol).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as e:
        raise ValueError("%s okunamadi: %s" % (yol, type(e).__name__))


def _sha_dosya(yol):
    try:
        return hashlib.sha256(Path(yol).read_bytes()).hexdigest()
    except OSError as e:
        raise ValueError("%s okunamadi: %s" % (yol, type(e).__name__))


def _hucre(deger):
    return str(deger).replace("|", "\\|").replace("\r", " ").replace(
        "\n", " ").strip()


def _sure(ms):
    try:
        ms = int(ms)
    except (TypeError, ValueError):
        return "—"
    if ms < 1000:
        return "%d ms" % ms
    return "%.1f s" % (ms / 1000.0)


def _kisa_hash(h):
    return str(h)[:16] + "…" if h else "—"


def _surum():
    """SURUM.md'deki tek guncel surum etiketini oku."""
    try:
        metin = (KOK / "SURUM.md").read_text(encoding="utf-8")
    except OSError as e:
        raise ValueError("SURUM.md okunamadi: %s" % type(e).__name__)
    eslesme = re.search(
        r"^Sürüm:\s*(v[0-9]+\.[0-9]+\.[0-9]+)\b", metin, re.MULTILINE)
    if not eslesme:
        raise ValueError("SURUM.md icinde surum etiketi yok")
    return eslesme.group(1)


def _sha256_akis(yol):
    """Dosyayi parca parca hash'le; icerigi bellekte tutma."""
    h = hashlib.sha256()
    bayt = 0
    try:
        with open(yol, "rb") as f:
            while True:
                parca = f.read(1024 * 1024)
                if not parca:
                    break
                h.update(parca)
                bayt += len(parca)
    except OSError as e:
        raise ValueError("girdi dosyasi okunamadi: %s" % type(e).__name__)
    return h.hexdigest(), bayt


def _girdi_listesi(girdi_metinleri, yollar=None):
    """ETIKET=YOL listesini yalniz etiket/hash/bayt kaydina cevir."""
    if not girdi_metinleri:
        raise ValueError("en az bir --girdi ETIKET=YOL gerekli")
    kok = KOK.resolve()
    etiketler = set()
    girdiler = []
    for metin in girdi_metinleri:
        if "=" not in metin:
            raise ValueError("--girdi bicimi ETIKET=YOL olmali")
        etiket, ham_yol = metin.split("=", 1)
        if not re.fullmatch(r"[a-z][a-z0-9-]{0,31}", etiket):
            raise ValueError("girdi etiketi gecersiz: kucuk harf, rakam, "
                             "tire; 1-32 karakter")
        if etiket in etiketler:
            raise ValueError("girdi etiketi yineleniyor: %s" % etiket)
        etiketler.add(etiket)
        if not ham_yol:
            raise ValueError("girdi yolu bos: %s" % etiket)
        yol = Path(ham_yol).expanduser()
        if not yol.is_file():
            raise ValueError("girdi dosyasi yok: %s" % etiket)
        yol = yol.resolve()
        if yol == kok or kok in yol.parents:
            raise ValueError(
                "girdi depo icinde: %s — makale metni depoya girmemeli"
                % etiket)
        ozet, bayt = _sha256_akis(yol)
        girdiler.append({"etiket": etiket, "sha256": ozet, "bayt": bayt})
        if yollar is not None:
            yollar.append(yol)
    return girdiler


def _surum_bagli(sonuc, surum):
    """SURUM.md dosyasini paketin sertifikali agacina bagla."""
    dosyalar = sonuc.get("manifest", {}).get("files") \
        if isinstance(sonuc.get("manifest"), dict) else None
    if not isinstance(dosyalar, list):
        raise ValueError("sonuc manifest dosya listesi yok")
    kayit = next((f for f in dosyalar if isinstance(f, dict)
                  and f.get("path") == "SURUM.md"), None)
    if not isinstance(kayit, dict) or not re.fullmatch(
            r"[0-9a-f]{64}", str(kayit.get("sha256", ""))):
        raise ValueError("SURUM.md paket agacinda kayitli degil")
    if _sha_dosya(KOK / "SURUM.md") != kayit["sha256"]:
        raise ValueError("surum etiketi paketin SURUM.md hash'iyle uyusmuyor")
    return surum


def _paket_manifest_dogrula(paket):
    """manifest.sha256 icindeki her dosyayi oku; paket butunlugunu sinar."""
    manifest = paket / "manifest.sha256"
    try:
        satirlar = manifest.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as e:
        raise ValueError("manifest.sha256 okunamadi: %s" % type(e).__name__)
    kok = paket.resolve()
    gorulen = set()
    for satir in satirlar:
        if not satir.strip():
            continue
        eslesme = re.fullmatch(r"([0-9a-f]{64})  (.+)", satir)
        if not eslesme:
            raise ValueError("manifest.sha256 satiri gecersiz")
        ozet, rel = eslesme.groups()
        if rel in gorulen or Path(rel).is_absolute() or ".." in Path(rel).parts:
            raise ValueError("manifest.sha256 yolu gecersiz: %s" % rel)
        yol = (paket / rel).resolve()
        if yol != kok and kok not in yol.parents:
            raise ValueError("manifest.sha256 yolu paket disina cikiyor")
        if not yol.is_file() or _sha_dosya(yol) != ozet:
            raise ValueError("paket dosyasi bozuk: %s" % rel)
        gorulen.add(rel)
    for zorunlu in (SONUC, ATTESTATION, MAKBUZ_JSON):
        if zorunlu not in gorulen:
            raise ValueError("manifest.sha256 zorunlu dosyayi icermiyor: %s"
                             % zorunlu)
    dosyalar = {str((paket / rel).resolve()) for rel in gorulen}
    dosyalar.add(str(manifest.resolve()))
    return _sha_dosya(manifest), dosyalar


def _calistirma_semasi():
    try:
        sema = json.loads(CALISTIRMA_SEMA_YOLU.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as e:
        raise ValueError("calistirma makbuz semasi okunamadi: %s"
                         % type(e).__name__)
    try:
        from jsonschema import Draft202012Validator
        Draft202012Validator.check_schema(sema)
    except Exception as e:
        raise ValueError("calistirma makbuz semasi gecersiz: %s" % e)
    return sema


def _calistirma_dogrula_veri(veri):
    sema = _calistirma_semasi()
    try:
        from jsonschema import Draft202012Validator, FormatChecker
        Draft202012Validator(
            sema, format_checker=FormatChecker()).validate(veri)
    except Exception as e:
        ilk = str(e).splitlines()[0][:240] if str(e) else type(e).__name__
        raise ValueError("calistirma makbuzu semaya uymuyor: %s" % ilk)
    if veri.get("icerik") != CALISTIRMA_ICERIK:
        raise ValueError("calistirma makbuzu icerik alani yalniz-hash degil")


def _calistirma_verisi(paket, girdi_metinleri, kullanim):
    paket = Path(paket)
    paket_manifest_sha, paket_dosyalar = _paket_manifest_dogrula(paket)
    sonuc = _json(paket / SONUC)
    at = _json(paket / ATTESTATION)
    makbuz = _json(paket / MAKBUZ_JSON)
    if not isinstance(sonuc, dict) or sonuc.get("schema") != SEMA_SONUC:
        raise ValueError("sonuc.json semasi %s degil" % SEMA_SONUC)
    if not isinstance(at, dict) or at.get("schema") != "ATLAS-KANIT/v1":
        raise ValueError("attestation.json semasi ATLAS-KANIT/v1 degil")
    if not isinstance(makbuz, dict) or makbuz.get("schema") != SEMA_MAKBUZ:
        raise ValueError("makbuz.json semasi %s degil" % SEMA_MAKBUZ)
    if sonuc.get("verdict") != "PASS" or sonuc.get("exit_code") != 0:
        raise ValueError("teslim makbuzu icin sonuc PASS olmali")
    if sonuc.get("findings") != []:
        raise ValueError("teslim makbuzu icin sonuc.findings bos olmali")
    komutlar, kalemler = _bag_dogrula(
        sonuc, at, makbuz, paket / ATTESTATION)
    kapilar = []
    for kalem in kalemler:
        if not isinstance(kalem, dict):
            raise ValueError("makbuz.json kalemi nesne degil")
        kid = kalem.get("id")
        komut = komutlar.get(kid)
        if not isinstance(komut, dict):
            raise ValueError("kapi makbuz.json'da yok: %s" % kid)
        if komut.get("exit_code") != 0 or komut.get("status") != "PASS":
            raise ValueError("teslim makbuzu icin butun kapilar PASS olmali")
        kanit = komut.get("stdout_sha256")
        if not isinstance(kid, str) or not kid:
            raise ValueError("kapi kimligi bos")
        if not isinstance(kanit, str) or not re.fullmatch(
                r"[0-9a-f]{64}", kanit):
            raise ValueError("kapi kanit hash'i gecersiz: %s" % kid)
        if kalem.get("id") != kid or kalem.get("stdout_sha256") != kanit:
            raise ValueError("kapi kaniti makbuz.json ile uyusmuyor: %s" % kid)
        log_yolu = _guvenli_log(paket, kalem.get("stdout") or "")
        if _sha_dosya(log_yolu) != kanit:
            raise ValueError("kapi ham kaniti bozuk: %s" % kid)
        kapilar.append({
            "kapi": kid,
            "rc": komut["exit_code"],
            "hukum": komut["status"],
            "kanit_sha256": kanit,
        })
    for alan in ("commit", "tree"):
        if not isinstance(sonuc.get(alan), str) or not re.fullmatch(
                r"[0-9a-f]{40}", sonuc[alan]):
            raise ValueError("sonuc.json %s bicimi gecersiz" % alan)
    kok = sonuc.get("manifest", {}).get("root_sha256") \
        if isinstance(sonuc.get("manifest"), dict) else None
    if not isinstance(kok, str) or not re.fullmatch(r"[0-9a-f]{64}", kok):
        raise ValueError("sonuc.json manifest.root_sha256 gecersiz")
    attestation_sha = _sha_dosya(paket / ATTESTATION)
    if attestation_sha != sonuc.get("attestation_sha256"):
        raise ValueError("attestation_sha256 baglari uyusmuyor")
    surum = _surum_bagli(sonuc, _surum())
    yollar = []
    girdiler = _girdi_listesi(girdi_metinleri, yollar)
    veri = {
        "schema": CALISTIRMA_SEMA,
        "uretildi": datetime.now(timezone.utc).replace(
            microsecond=0).isoformat().replace("+00:00", "Z"),
        "surum": surum,
        "commit": sonuc["commit"],
        "tree": sonuc["tree"],
        "tree_sha256": kok,
        "attestation_sha256": attestation_sha,
        "paket_manifest_sha256": paket_manifest_sha,
        "kullanim": kullanim,
        "icerik": CALISTIRMA_ICERIK,
        "girdiler": girdiler,
        "kapilar": kapilar,
    }
    _calistirma_dogrula_veri(veri)
    return veri, yollar, paket_dosyalar


def calistirma_yaz(paket, girdi_metinleri, kullanim, cikti):
    """Dis teslim icin iceriksiz JSON makbuzu yaz."""
    veri, girdi_yollari, paket_dosyalar = _calistirma_verisi(
        paket, girdi_metinleri, kullanim)
    metin = json.dumps(veri, ensure_ascii=False, indent=2,
                       sort_keys=True) + "\n"
    if cikti in (None, "", "-"):
        sys.stdout.write(metin)
        return 0
    paket_dosyalar.add(str((Path(paket) / MAKBUZ_MD).resolve()))
    hedef = Path(cikti).expanduser().resolve()
    if hedef.exists() and hedef.is_dir():
        raise ValueError("cikti dosya degil, dizin: %s" % hedef)
    if str(hedef) in {str(p) for p in girdi_yollari} or \
            str(hedef) in paket_dosyalar:
        raise ValueError("cikti girdi veya paket kanitiyla cakisamaz")
    hedef.parent.mkdir(parents=True, exist_ok=True)
    gecici = None
    try:
        fd, gecici = tempfile.mkstemp(prefix=hedef.name + ".",
                                      dir=str(hedef.parent))
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(metin)
        os.replace(gecici, hedef)
        gecici = None
    finally:
        if gecici is not None:
            try:
                os.unlink(gecici)
            except OSError:
                pass
    print("CALISTIRMA MAKBUZU: YAZILDI %s" % hedef)
    return 0


def calistirma_dogrula(yol):
    """Makbuzun semasini ve iceriksiz alanini denetle."""
    veri = _json(yol)
    _calistirma_dogrula_veri(veri)
    print("PASS CALISTIRMA-MAKBUZU — %s · %d girdi · %d kapi" % (
        veri.get("schema"), len(veri.get("girdiler", [])),
        len(veri.get("kapilar", []))))
    return 0


def _guvenli_log(paket, rel):
    """Paket disina cikan log yolunu reddet."""
    ad = Path(str(rel))
    if ad.is_absolute() or ".." in ad.parts:
        raise ValueError("ham log yolu paket disina cikiyor")
    kok = paket.resolve()
    yol = (paket / ad).resolve()
    if yol != kok and kok not in yol.parents:
        raise ValueError("ham log yolu paket disina cikiyor")
    return yol


def _bag_dogrula(sonuc, at, makbuz, at_yolu):
    if not isinstance(sonuc, dict) or sonuc.get("schema") != SEMA_SONUC:
        raise ValueError("sonuc.json semasi %s degil" % SEMA_SONUC)
    if not isinstance(at, dict):
        raise ValueError("attestation.json nesne degil")
    if not isinstance(makbuz, dict) or makbuz.get("schema") != SEMA_MAKBUZ:
        raise ValueError("makbuz.json semasi %s degil" % SEMA_MAKBUZ)
    for alan in ("commit", "tree"):
        if not sonuc.get(alan) or sonuc.get(alan) != at.get(alan) or \
                sonuc.get(alan) != makbuz.get(alan):
            raise ValueError("%s commit/tree baglari uyusmuyor" % alan)
    try:
        kok = sonuc["manifest"]["root_sha256"]
    except (KeyError, TypeError):
        raise ValueError("sonuc.json manifest.root_sha256 yok")
    if not kok or kok != at.get("tree_sha256") or \
            kok != makbuz.get("tree_sha256"):
        raise ValueError("tree_sha256 baglari uyusmuyor")
    at_sha = _sha_dosya(at_yolu)
    if at_sha != sonuc.get("attestation_sha256") or \
            at_sha != makbuz.get("attestation_sha256"):
        raise ValueError("attestation_sha256 baglari uyusmuyor")
    komutlar = sonuc.get("commands")
    kalemler = makbuz.get("items")
    if not isinstance(komutlar, list) or not komutlar or \
            not isinstance(kalemler, list) or not kalemler:
        raise ValueError("komut/kalem listesi bos")
    if sonuc.get("command_count") != len(komutlar) or \
            makbuz.get("command_count") != len(kalemler) or \
            len(komutlar) != len(kalemler):
        raise ValueError("komut sayilari uyusmuyor")
    return {c.get("id"): c for c in komutlar}, kalemler


def _iddia_verisi(metin):
    """iddia stdout'undan butun iddia satirlarini ve ozeti cikar."""
    iddialar = []
    for satir in metin.splitlines():
        m = re.match(
            r"^\s*(PASS|FAIL|ATLANDI|AG|BEYAN|OLCULMEDI)\s+"
            r"(IDD-\d+)\s+(.*)$", satir)
        if not m:
            continue
        durum, kimlik, kalan = m.groups()
        deger = "—"
        eslesme = re.search(r"(\S+)\s+=\s+(\S+)\s*$", kalan)
        if not eslesme:
            eslesme = re.search(r"\bolcum\s*=?\s*(\S+)\s*$", kalan)
        if eslesme:
            deger = eslesme.group(2) if eslesme.lastindex == 2 \
                else eslesme.group(1)
        elif durum == "PASS" and kalan.rstrip().endswith("OLGU-LINT PASS"):
            deger = "OLGU-LINT PASS"
        iddialar.append((kimlik, durum, deger))
    iddialar.sort(key=lambda x: x[0])
    m = re.search(
        r"^\s*olculdu=(\d+)\s*·\s*gecen=(\d+)\s*·\s*kalan=(\d+)"
        r"\s*·\s*ag=(\d+)\s*·\s*beyan=(\d+)\s*·\s*olculmedi=(\d+)",
        metin, re.M)
    ozet = None
    if m:
        ozet = ("olculdu=%s · gecen=%s · kalan=%s · ag=%s · beyan=%s · "
                "olculmedi=%s" % m.groups())
    return iddialar, ozet


def _iddia_tablosu(iddialar):
    """Butun iddialari hukme gore kompakt gruplar; sayfa sinirini korur."""
    satirlar = ["| Hüküm | İddialar ve ölçüm |", "|---|---|"]
    if not iddialar:
        satirlar.append("| — | Bu pakette iddia tablosu yok |")
        return satirlar
    gruplar = {}
    for kimlik, durum, deger in iddialar:
        gruplar.setdefault(durum, []).append((kimlik, deger))
    sira = ("PASS", "FAIL", "ATLANDI", "AG", "BEYAN", "OLCULMEDI")
    for durum in sira:
        kayitlar = gruplar.get(durum, [])
        for i in range(0, len(kayitlar), 7):
            parca = " · ".join(
                "`%s`=%s" % (_hucre(k), _hucre(d))
                for k, d in kayitlar[i:i + 7])
            satirlar.append("| %s | %s |" % (
                durum if i == 0 else "", parca))
    return satirlar


def uret(paket):
    """Paketteki kanitlardan MAKBUZ.md metnini deterministik uret."""
    paket = Path(paket)
    sonuc = _json(paket / SONUC)
    at = _json(paket / ATTESTATION)
    makbuz = _json(paket / MAKBUZ_JSON)
    komutlar, kalemler = _bag_dogrula(
        sonuc, at, makbuz, paket / ATTESTATION)

    iddia_metni = ""
    for kalem in kalemler:
        if kalem.get("id") != "iddia":
            continue
        yol = _guvenli_log(paket, kalem.get("stdout") or "")
        try:
            iddia_metni = yol.read_text(encoding="utf-8")
        except OSError as e:
            raise ValueError("iddia ham kaydi okunamadi: %s" % type(e).__name__)
    iddialar, iddia_ozet = _iddia_verisi(iddia_metni)
    ortam = at.get("tool_versions")
    if not isinstance(ortam, dict):
        raise ValueError("attestation tool_versions yok")

    satirlar = [
        "# ATLAS Doğrulama Makbuzu",
        "",
        "> Üretilmiştir; elle düzenlenmez. Tek kaynak aynı `make kanit` "
        "paketidir: `sonuc.json`, `attestation.json`, `makbuz.json`, "
        "`komutlar/`.",
        "",
        "## Kimlik",
        "",
        "| Alan | Değer | Alan | Değer |",
        "|---|---|---|---|",
        "| Commit | `%s` | Tree | `%s` |" % (
            _hucre(sonuc.get("commit")), _hucre(sonuc.get("tree"))),
        "| Tree SHA-256 | `%s` | İzlenen dosya | %s |" % (
            _hucre(sonuc.get("manifest", {}).get("root_sha256")),
            _hucre(at.get("file_count"))),
        "| Üretim zamanı | `%s` | Paket hükmü | **%s** (%s) |" % (
            _hucre(sonuc.get("generated_at")),
            _hucre(sonuc.get("verdict")), _hucre(sonuc.get("exit_code"))),
        "",
        "## Ortam",
        "",
        "| Alan | Değer | Alan | Değer |",
        "|---|---|---|---|",
        "| Python | `%s` | OS / mimari | `%s / %s` |" % (
            _hucre(ortam.get("python", "—")), _hucre(ortam.get("os", "—")),
            _hucre(ortam.get("arch", "—"))),
        "| Platform | `%s` | requirements-dev SHA-256 (kısa) | `%s` |" % (
            _hucre(ortam.get("platform", "—")),
            _kisa_hash(ortam.get("requirements_dev_sha256"))),
        "| pip freeze SHA-256 (kısa) | `%s` | Make | `%s` |" % (
            _kisa_hash(ortam.get("pip_freeze_sha256")),
            _hucre(ortam.get("make", "—"))),
        "| Git | `%s` | | |" % _hucre(ortam.get("git", "—")),
        "",
        "## İddia tablosu",
        "",
        ("**Özet:** `%s`" % _hucre(iddia_ozet)) if iddia_ozet
        else "**Özet:** — (bu pakette `make iddia` çıktısı yok)",
        "",
    ]
    satirlar += _iddia_tablosu(iddialar)
    satirlar += [
        "",
        "## Ham kanıt",
        "",
        "| Komut | rc | Süre | Ham çıktı satırı | stdout SHA-256 | "
        "stderr SHA-256 |",
        "|---|---|---|---|---|---|",
    ]
    for kalem in kalemler:
        kid = kalem.get("id")
        komut = komutlar.get(kid, {})
        # Tam log yolu ve hash `makbuz.json`dadir; sayfada yol tekrari yerine
        # kisa hash tutulur, boylece tek sayfa genisligi korunur.
        satirlar.append("| `%s` | %s | %s | %s | `%s` | `%s` |" % (
            _hucre(kid), _hucre(kalem.get("exit_code")),
            _sure(komut.get("duration_ms")),
            _hucre(kalem.get("raw_line")),
            _kisa_hash(kalem.get("stdout_sha256")),
            _kisa_hash(kalem.get("stderr_sha256"))))
    satirlar += [
        "",
        "Ham dosyalar `komutlar/` altındadır. Tam SHA-256 ve bayt "
        "sayıları `makbuz.json` ile `manifest.sha256` içindedir. "
        "`make makbuz-dogrula` bu sayfayı kaynaklardan yeniden üretip "
        "birebir karşılaştırır.",
        "",
    ]
    return "\n".join(satirlar)


def makbuz_yaz(paket):
    """MAKBUZ.md'yi yaz; `kanit.py` ayni kosuda cagirir."""
    paket = Path(paket)
    metin = uret(paket)
    hedef = paket / MAKBUZ_MD
    hedef.write_text(metin, encoding="utf-8")
    return hedef


def kontrol(paket):
    """Mevcut MAKBUZ.md'yi kaynaklardan yeniden uretilen metinle karsilastir."""
    paket = Path(paket)
    hedef = paket / MAKBUZ_MD
    if not hedef.is_file():
        print("FAIL MAKBUZ: dosya yok — %s" % hedef)
        return 1
    try:
        beklenen = uret(paket)
    except (OSError, ValueError) as e:
        print("FAIL MAKBUZ: kaynak kanit okunamadi — %s" % e)
        return 1
    try:
        bulunan = hedef.read_text(encoding="utf-8")
    except OSError as e:
        print("FAIL MAKBUZ: dosya okunamadi — %s" % e)
        return 1
    satirlar = bulunan.splitlines()
    genislik = max((len(satir) for satir in satirlar), default=0)
    if len(satirlar) > AZAMI_SATIR or genislik > AZAMI_GENISLIK:
        print("FAIL MAKBUZ: tek sayfa siniri — %d satir · azami %d "
              "karakter (sinir %d/%d)" % (
                  len(satirlar), genislik, AZAMI_SATIR, AZAMI_GENISLIK))
        return 1
    if bulunan != beklenen:
        print("FAIL MAKBUZ: içerik kaynaklardan yeniden üretilenle aynı "
              "değil — elle düzenlenmiş veya bayat")
        return 1
    print("PASS MAKBUZ — %d satir · azami %d karakter" % (
        len(satirlar), genislik))
    print("MAKBUZ.md: TEMIZ — paketteki kanitlardan birebir yeniden "
          "uretildi.")
    return 0


def main():
    ap = argparse.ArgumentParser(
        description="ATLAS tek sayfalik makbuz ve iceriksiz dis teslim makbuzu")
    ap.add_argument("--paket", default=str(KOK / "kanit-paketi"),
                    help="kanit-paketi dizini")
    ap.add_argument("--yaz", action="store_true",
                    help="MAKBUZ.md'yi yeniden uret")
    ap.add_argument("--kontrol", action="store_true",
                    help="MAKBUZ.md'yi yeniden uretip karsilastir (varsayilan)")
    ap.add_argument("--calistirma", action="store_true",
                    help="dis teslim icin iceriksiz JSON makbuz uret")
    ap.add_argument("--girdi", action="append", default=[],
                    metavar="ETIKET=YOL",
                    help="dis girdi dosyasi; yalniz hash/bayt yazilir")
    ap.add_argument("--kullanim", choices=("dis-makale", "dis-teslim"),
                    default="dis-makale",
                    help="makbuz kullanim turu")
    ap.add_argument("--cikti", default="-",
                    help="JSON cikti yolu; - stdout (varsayilan)")
    ap.add_argument("--calistirma-dogrula", metavar="YOL",
                    help="mevcut calistirma makbuzunu semayla denetle")
    a = ap.parse_args()
    if a.yaz and a.kontrol:
        print("FAIL MAKBUZ: --yaz ve --kontrol birlikte kullanilamaz")
        return 2
    if a.calistirma and (a.yaz or a.kontrol or a.calistirma_dogrula):
        print("FAIL CALISTIRMA-MAKBUZU: --calistirma tek basina kullanilir")
        return 2
    if a.calistirma_dogrula and (a.yaz or a.kontrol):
        print("FAIL CALISTIRMA-MAKBUZU: --calistirma-dogrula tek basina "
              "kullanilir")
        return 2
    try:
        if a.calistirma:
            return calistirma_yaz(a.paket, a.girdi, a.kullanim, a.cikti)
        if a.calistirma_dogrula:
            return calistirma_dogrula(a.calistirma_dogrula)
        if a.yaz:
            hedef = makbuz_yaz(a.paket)
            print("MAKBUZ: YAZILDI %s" % hedef)
            return 0
        return kontrol(a.paket)
    except (OSError, ValueError) as e:
        print("FAIL MAKBUZ: %s" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
