#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""makbuz_selftest.py — MAKBUZ.md deterministik mi ve elle mudahaleye kapali mi.

Gecici bir paket kurar, `tools/makbuz.py` ile yazar ve yalniz gecici
kopyalarda sunlari sinar:
  * ayni kaynak iki kez ayni bayt makbuzu verir,
  * makbuza elle satir eklenirse `--kontrol` kirmizi olur,
  * iddia ham ciktisi degisince makbuz bayatlar,
  * makbuz silinirse acik hata verir.

Kullanim: python3 tools/makbuz_selftest.py
CIKIS: 0 = butun kontroller beklendigi gibi · 1 = sapma/kurulum hatasi
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
ARAC = KOK / "tools" / "makbuz.py"
COMMIT = "a" * 40
TREE = "b" * 40
TREE_SHA = "c" * 64
ENV = {
    "python": "3.9.6",
    "os": "Darwin",
    "arch": "arm64",
    "platform": "test-platform",
    "requirements_dev_sha256": "1" * 64,
    "pip_freeze_sha256": "2" * 64,
    "make": "GNU Make 3.81",
    "git": "git version test",
}


def sha(metin):
    return hashlib.sha256(metin.encode("utf-8")).hexdigest()


def kos(paket, *ek):
    return subprocess.run(
        [sys.executable, str(ARAC), "--paket", str(paket), *ek],
        cwd=str(KOK), capture_output=True, text=True, timeout=60,
    )


def paket_kur(kok):
    komutlar = kok / "komutlar"
    komutlar.mkdir(parents=True)
    dogrula = "  HUKUM: PASS — 8/8 kalem gecti\n"
    iddia = (
        "  PASS      IDD-01  ornek 8/8          8/8          = 8/8\n"
        "  PASS      IDD-02  ornek 1/1          1/1          = 1/1\n"
        "  AG        IDD-03  ornek ag gerekli\n"
        "  BEYAN     IDD-04  ornek tarihli beyan\n"
        "  OLCULMEDI IDD-05  ornek olculmedi\n"
        "  olculdu=2 · gecen=2 · kalan=0 · ag=1 · beyan=1 · "
        "olculmedi=1\n"
    )
    (komutlar / "01-dogrula.stdout.txt").write_text(dogrula, encoding="utf-8")
    (komutlar / "01-dogrula.stderr.txt").write_text("", encoding="utf-8")
    (komutlar / "02-iddia.stdout.txt").write_text(iddia, encoding="utf-8")
    (komutlar / "02-iddia.stderr.txt").write_text("", encoding="utf-8")
    att = {
        "schema": "ATLAS-KANIT/v1",
        "commit": COMMIT,
        "tree": TREE,
        "tree_sha256": TREE_SHA,
        "file_count": 1,
        "tool_versions": ENV,
    }
    att_metin = json.dumps(att, ensure_ascii=False, indent=2) + "\n"
    (kok / "attestation.json").write_text(att_metin, encoding="utf-8")
    att_sha = sha(att_metin)
    commands = [
        {
            "id": "dogrula", "argv": ["make", "dogrula"], "exit_code": 0,
            "status": "PASS", "duration_ms": 1200,
            "stdout_sha256": sha(dogrula), "stderr_sha256": sha(""),
            "stdout_bytes": len(dogrula.encode()), "stderr_bytes": 0,
            "finding_ids": [],
        },
        {
            "id": "iddia", "argv": ["make", "iddia"], "exit_code": 0,
            "status": "PASS", "duration_ms": 800,
            "stdout_sha256": sha(iddia), "stderr_sha256": sha(""),
            "stdout_bytes": len(iddia.encode()), "stderr_bytes": 0,
            "finding_ids": [],
        },
    ]
    sonuc = {
        "schema": "ATLAS-DOGRULAMA/v1",
        "generated_at": "2026-01-01T00:00:00Z",
        "commit": COMMIT, "tree": TREE, "exit_code": 0,
        "verdict": "PASS", "command_count": len(commands),
        "attestation_sha256": att_sha,
        "commands": commands, "findings": [],
        "manifest": {"algorithm": "sha256", "root_sha256": TREE_SHA,
                     "files": []},
        "package": {"format": "directory", "manifest_file": "manifest.sha256",
                    "attestation_file": "attestation.json",
                    "log_directory": "komutlar"},
    }
    (kok / "sonuc.json").write_text(
        json.dumps(sonuc, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    makbuz = {
        "schema": "ATLAS-MAKBUZ/v1",
        "generated_at": "2026-01-01T00:00:00Z",
        "commit": COMMIT, "tree": TREE, "tree_sha256": TREE_SHA,
        "attestation_sha256": att_sha, "command_count": len(commands),
        "items": [
            {
                "id": "dogrula", "argv": ["make", "dogrula"],
                "exit_code": 0, "status": "PASS",
                "raw_line": "  HUKUM: PASS — 8/8 kalem gecti",
                "raw_line_sha256": sha("  HUKUM: PASS — 8/8 kalem gecti"),
                "stdout": "komutlar/01-dogrula.stdout.txt",
                "stderr": "komutlar/01-dogrula.stderr.txt",
                "stdout_sha256": sha(dogrula), "stderr_sha256": sha(""),
            },
            {
                "id": "iddia", "argv": ["make", "iddia"],
                "exit_code": 0, "status": "PASS",
                "raw_line": "  PASS      IDD-02  ornek 1/1          1/1"
                            "          = 1/1",
                "raw_line_sha256": sha(
                    "  PASS      IDD-02  ornek 1/1          1/1"
                    "          = 1/1"),
                "stdout": "komutlar/02-iddia.stdout.txt",
                "stderr": "komutlar/02-iddia.stderr.txt",
                "stdout_sha256": sha(iddia), "stderr_sha256": sha(""),
            },
        ],
    }
    (kok / "makbuz.json").write_text(
        json.dumps(makbuz, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")


def main():
    sayi = 0
    hatalar = []

    def bekle(ad, gecti, ayrinti=""):
        nonlocal sayi
        sayi += 1
        if gecti:
            print("PASS " + ad)
            return
        print("KALDI " + ad)
        for satir in str(ayrinti).strip().splitlines()[-8:]:
            print("  | " + satir)
        hatalar.append(ad)

    with tempfile.TemporaryDirectory(prefix="makbuz-oztest-") as td:
        kok = Path(td) / "paket"
        kok.mkdir()
        paket_kur(kok)

        ilk = kos(kok, "--yaz")
        bekle("makbuz yazildi", ilk.returncode == 0
              and (kok / "MAKBUZ.md").is_file(), ilk.stdout + ilk.stderr)
        once = (kok / "MAKBUZ.md").read_bytes() if (
            kok / "MAKBUZ.md").is_file() else b""
        ikinci = kos(kok, "--yaz")
        sonra = (kok / "MAKBUZ.md").read_bytes() if (
            kok / "MAKBUZ.md").is_file() else b""
        bekle("ayni kaynak ayni makbuz", ikinci.returncode == 0
              and once == sonra and once, "makbuz baytlari degisti")

        metin = (kok / "MAKBUZ.md").read_text(encoding="utf-8")
        bekle("olcum degerleri tabloda",
              "`IDD-01`=8/8" in metin and "`IDD-02`=1/1" in metin,
              "olculen deger kayboldu")
        bekle("AG/BEYAN/OLCULMEDI tabloda",
              "`IDD-03`" in metin and "| AG |" in metin
              and "| BEYAN |" in metin and "| OLCULMEDI |" in metin,
              "olculmeyen iddia grubu kayboldu")
        bekle("tek sayfa sinirinda", len(metin.splitlines()) <= 48
              and max((len(s) for s in metin.splitlines()), default=0) <= 220,
              "satir/karakter siniri asildi")

        kontrol = kos(kok, "--kontrol")
        bekle("temel kontrol PASS", kontrol.returncode == 0
              and "PASS MAKBUZ" in kontrol.stdout, kontrol.stdout +
              kontrol.stderr)

        (kok / "MAKBUZ.md").write_text(
            (kok / "MAKBUZ.md").read_text(encoding="utf-8") + "\nELLE EK\n",
            encoding="utf-8")
        elle = kos(kok, "--kontrol")
        bekle("elle eklenen satir kirmizi", elle.returncode == 1
              and "FAIL MAKBUZ" in elle.stdout,
              elle.stdout + elle.stderr)

        (kok / "komutlar" / "02-iddia.stdout.txt").write_text(
            (kok / "komutlar" / "02-iddia.stdout.txt").read_text(
                encoding="utf-8").replace("1/1", "9/9"),
            encoding="utf-8")
        bayat = kos(kok, "--kontrol")
        bekle("degisen iddia ham kaniti bayatlatir", bayat.returncode == 1
              and "FAIL MAKBUZ" in bayat.stdout,
              bayat.stdout + bayat.stderr)

        (kok / "MAKBUZ.md").unlink()
        yok = kos(kok, "--kontrol")
        bekle("makbuz yoksa kirmizi", yok.returncode == 1
              and "FAIL MAKBUZ" in yok.stdout,
              yok.stdout + yok.stderr)

        (kok / "MAKBUZ.md").write_text(
            once.decode("utf-8"), encoding="utf-8")
        makbuz_json = kok / "makbuz.json"
        veri = json.loads(makbuz_json.read_text(encoding="utf-8"))
        veri["items"][0]["stdout"] = "../disari.txt"
        makbuz_json.write_text(
            json.dumps(veri, ensure_ascii=False, indent=2, sort_keys=True)
            + "\n", encoding="utf-8")
        kacak = kos(kok, "--kontrol")
        bekle("paket disi log yolu reddedilir", kacak.returncode == 1
              and "FAIL MAKBUZ" in kacak.stdout,
              kacak.stdout + kacak.stderr)

    if hatalar:
        print("\nMAKBUZ OZ-TEST: FAIL — %d/%d" % (len(hatalar), sayi))
        return 1
    print("\nMAKBUZ OZ-TEST: PASS — %d/%d" % (sayi, sayi))
    return 0


if __name__ == "__main__":
    sys.exit(main())
