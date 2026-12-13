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
SEMA_SONUC = "ATLAS-DOGRULAMA/v1"
SEMA_MAKBUZ = "ATLAS-MAKBUZ/v1"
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
        "| Komut | rc | Süre | Ham çıktı satırı | stdout (kısa) | "
        "stderr (kısa) |",
        "|---|---|---|---|---|---|",
    ]
    for kalem in kalemler:
        kid = kalem.get("id")
        komut = komutlar.get(kid, {})
        stdout = Path(str(kalem.get("stdout") or "")).name
        stderr = Path(str(kalem.get("stderr") or "")).name
        satirlar.append("| `%s` | %s | %s | %s | `%s` `%s` | `%s` `%s` |" % (
            _hucre(kid), _hucre(kalem.get("exit_code")),
            _sure(komut.get("duration_ms")),
            _hucre(kalem.get("raw_line")),
            _hucre(stdout), _kisa_hash(kalem.get("stdout_sha256")),
            _hucre(stderr), _kisa_hash(kalem.get("stderr_sha256"))))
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
            hedef = makbuz_yaz(a.paket)
            print("MAKBUZ: YAZILDI %s" % hedef)
            return 0
        return kontrol(a.paket)
    except (OSError, ValueError) as e:
        print("FAIL MAKBUZ: %s" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
