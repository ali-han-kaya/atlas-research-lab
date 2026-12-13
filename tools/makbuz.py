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

CIKIS: 0 = makbuz guncel · 1 = makbuz yok/farkli · 2 = kullanim hatasi
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
MAKBUZ_MD = "MAKBUZ.md"
SONUC = "sonuc.json"
ATTESTATION = "attestation.json"
MAKBUZ_JSON = "makbuz.json"
LOG_DIZINI = "komutlar"
SEMA_SONUC = "ATLAS-DOGRULAMA/v1"
SEMA_MAKBUZ = "ATLAS-MAKBUZ/v1"

ORTAM_ALANLARI = [
    ("python", "Python"),
    ("os", "OS"),
    ("arch", "Mimari"),
    ("platform", "Platform"),
    ("requirements_dev_sha256", "requirements-dev.txt SHA-256"),
    ("pip_freeze_sha256", "pip freeze SHA-256"),
    ("make", "Make"),
    ("git", "Git"),
]


def _json(yol):
    try:
        return json.loads(Path(yol).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as e:
        raise ValueError("%s okunamadi: %s" % (yol, type(e).__name__))


def _sha_metin(metin):
    return hashlib.sha256(metin.encode("utf-8")).hexdigest()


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
    """iddia stdout'undan olculen iddia satirlarini ve ozeti cikar."""
    iddialar = []
    for satir in metin.splitlines():
        m = re.match(
            r"^\s*(PASS|FAIL|ATLANDI)\s+(IDD-\d+)\s+(.*)$", satir)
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
    satirlar = [
        "| İddia | Hüküm | Ölçüm | İddia | Hüküm | Ölçüm |",
        "|---|---|---|---|---|---|",
    ]
    if not iddialar:
        satirlar.append("| — | — | Bu pakette iddia tablosu yok | | | |")
        return satirlar
    for i in range(0, len(iddialar), 2):
        sol = iddialar[i]
        sag = iddialar[i + 1] if i + 1 < len(iddialar) else None
        sol_hucre = "| `%s` | %s | `%s`" % (
            _hucre(sol[0]), _hucre(sol[1]), _hucre(sol[2]))
        if sag is None:
            satirlar.append(sol_hucre + " |  |  |  |")
        else:
            satirlar.append(sol_hucre + " | `%s` | %s | `%s` |" % (
                _hucre(sag[0]), _hucre(sag[1]), _hucre(sag[2])))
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
        yol = paket / str(kalem.get("stdout") or "")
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
        "> Bu makbuz üretilmiştir; elle düzenlenmez. Tek kaynak aynı "
        "`make kanit` paketidir: `sonuc.json`, `attestation.json`, "
        "`makbuz.json` ve `komutlar/`.",
        "",
        "## Kimlik",
        "",
        "| Alan | Değer |",
        "|---|---|",
        "| Commit | `%s` |" % _hucre(sonuc.get("commit")),
        "| Tree | `%s` |" % _hucre(sonuc.get("tree")),
        "| Tree SHA-256 | `%s` |" % _hucre(
            sonuc.get("manifest", {}).get("root_sha256")),
        "| İzlenen dosya | %s |" % _hucre(at.get("file_count")),
        "| Üretim zamanı | `%s` |" % _hucre(sonuc.get("generated_at")),
        "| Paket hükmü | **%s** (çıkış kodu %s) |" % (
            _hucre(sonuc.get("verdict")), _hucre(sonuc.get("exit_code"))),
        "| Attestation SHA-256 | `%s` |" % _hucre(
            sonuc.get("attestation_sha256")),
        "",
        "## Ortam",
        "",
        "| Alan | Değer | Alan | Değer |",
        "|---|---|---|---|",
    ]
    for i in range(0, len(ORTAM_ALANLARI), 2):
        sol = ORTAM_ALANLARI[i]
        sag = ORTAM_ALANLARI[i + 1] if i + 1 < len(ORTAM_ALANLARI) else None
        satirlar.append("| %s | `%s` | %s | %s |" % (
            sol[1], _hucre(ortam.get(sol[0], "—")),
            sag[1] if sag else "",
            ("`%s`" % _hucre(ortam.get(sag[0], "—"))) if sag else ""))
    satirlar += [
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
        "| Komut | rc | Süre | Ham çıktı satırı |",
        "|---|---|---|---|",
    ]
    for kalem in kalemler:
        kid = kalem.get("id")
        komut = komutlar.get(kid, {})
        satirlar.append("| `%s` | %s | %s | %s |" % (
            _hucre(kid), _hucre(kalem.get("exit_code")),
            _sure(komut.get("duration_ms")),
            _hucre(kalem.get("raw_line"))))
    satirlar += [
        "",
        "| Akış | Ham dosya | SHA-256 (ilk 16) | Bayt |",
        "|---|---|---|---|",
    ]
    for kalem in kalemler:
        for akis in ("stdout", "stderr"):
            satirlar.append("| %s | `%s` | `%s` | %s |" % (
                akis, _hucre(kalem.get(akis)),
                _kisa_hash(kalem.get(akis + "_sha256")),
                _hucre(komutlar.get(kalem.get("id"), {}).get(
                    akis + "_bytes", ""))))
    satirlar += [
        "",
        "**Sınır:** Bu makbuz yalnız paketteki kanıtları özetler. Tam ham "
        "çıktı `komutlar/`, tam SHA-256 değerleri `makbuz.json` ve "
        "`manifest.sha256` içindedir. `make makbuz-dogrula` makbuzu aynı "
        "kaynaklardan yeniden üretip birebir karşılaştırır.",
        "",
    ]
    return "\n".join(satirlar)


def yaz(paket):
    """MAKBUZ.md'yi yaz; yolu dondur."""
    paket = Path(paket)
    metin = uret(paket)
    hedef = paket / MAKBUZ_MD
    hedef.write_text(metin, encoding="utf-8")
    return hedef


def makbuz_yaz(paket):
    """`kanit.py` ile ayni kosuda MAKBUZ.md'yi yaz."""
    return yaz(paket)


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
    if bulunan != beklenen:
        print("FAIL MAKBUZ: içerik kaynaklardan yeniden üretilenle aynı "
              "değil — elle düzenlenmiş veya bayat")
        return 1
    print("PASS MAKBUZ")
    print("MAKBUZ.md: TEMIZ — paketteki kanitlardan birebir yeniden "
          "uretildi.")
    return 0


def main():
    ap = argparse.ArgumentParser(description="ATLAS tek sayfalik makbuz")
    ap.add_argument("--paket", default=str(KOK / "kanit-paketi"),
                    help="kanit-paketi dizini")
    ap.add_argument("--yaz", action="store_true",
                    help="MAKBUZ.md'yi yeniden uret")
    ap.add_argument("--kontrol", action="store_true",
                    help="MAKBUZ.md'yi yeniden uretip karsilastir (varsayilan)")
    a = ap.parse_args()
    if a.yaz and a.kontrol:
        print("FAIL MAKBUZ: --yaz ve --kontrol birlikte kullanilamaz")
        return 2
    try:
        if a.yaz:
            hedef = yaz(a.paket)
            print("MAKBUZ: YAZILDI %s" % hedef)
            return 0
        return kontrol(a.paket)
    except (OSError, ValueError) as e:
        print("FAIL MAKBUZ: %s" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
