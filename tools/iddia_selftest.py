#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IDDIA HIZLI KIP TESTI — atlanan satirin PASS sayilmadigini kanitla.

Gecici bir kok kurulur; iddia.py oraya kopyalanir ve sahte `dogrula.py` /
`mutasyon_bataryasi.py` betikleri yalnizca kostuklarinda bir marker yazar.
Boylece "hizli kip gercekten kosmadi" iddiasi cikti metninden degil, yan etkiden
okunur.

Vakalar:
  * --hizli: hizli satir olculur, agir satirlar ATLANDI basilir, marker yok.
  * --hizli: agir satirin ham kaniti eksik olsa da hizli kosu gecerlidir.
  * tam kosu: agir kanit eksikse fail-closed rc=2; kanit tamamsa kosar.
  * --yaz --hizli: kismi anlik goruntu yazmayi reddeder, dosya degismez.
  * --hizli --sadece <agir>: olculecek satir yoksa rc=2, komut kosmaz.

CIKIS: 0 = butun vakalar gecti · 1 = en az bir vaka kirmizi
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ARAC = Path(__file__).resolve().with_name("iddia.py")
KOK = Path(__file__).resolve().parents[1]
KAPI_MODUL = KOK / "tools" / "kapi_cikti.py"
KAPI_SEMA = KOK / "schemas" / "atlas-kapi-cikti.schema.json"
OZET = ("<!-- IDDIA-OZET:BASLA -->\n"
        "olculdu=3 · ag=0 · beyan=0 · olculmedi=0\n"
        "<!-- IDDIA-OZET:BITIR -->\n")
HIZLI_KOMUT = ["{py}", "-c",
               "import pathlib; pathlib.Path('hizli.marker').write_text('x'); "
               "print('HIZLI 7/7')"]
AGIR_DOGRULA = ["{py}", "tools/dogrula.py"]
AGIR_MUTASYON = ["{py}", "tools/mutasyon_bataryasi.py"]


def _yaz(yol, metin):
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(metin, encoding="utf-8")


def _json_yaz(yol, veri):
    _yaz(yol, json.dumps(veri, ensure_ascii=False, indent=2) + "\n")


def _defter_oku(kok):
    return json.loads((kok / "tools" / "iddia_defteri.json").read_text(
        encoding="utf-8"))


def _kanit_yolu(kok, defter=None):
    """Ham kanit yolunu defterdeki tek alandan coz."""
    defter = defter or _defter_oku(kok)
    return kok / defter["olcum_dosyasi"]


def _ozet_yaz(kok, icerik=OZET):
    _yaz(kok / "docs" / "IDDIA-OZET.md", icerik)


def _kapi_modulu(kok):
    """Gerçek kökteki sözleşme modülünü ve şemasını fikstüre taşı.

    `iddia.py` kapı satırları için `kapi_cikti`yi içe aktarır; fikstür bu
    modülü taşımazsa hızlı kip hiç çalışmaz ve test gerçek davranışı değil
    kendi eksikliğini ölçer.
    """
    shutil.copy2(KAPI_MODUL, kok / "tools" / KAPI_MODUL.name)
    (kok / "schemas").mkdir(parents=True, exist_ok=True)
    shutil.copy2(KAPI_SEMA, kok / "schemas" / KAPI_SEMA.name)


def _defter(kok):
    return {
        "olcum_dosyasi": "tools/iddia_olcum.json",
        "kapsam": {"dahil": ["README.md"], "sayisal_istisna": []},
        "iddialar": [
            {
                "id": "IDD-01",
                "iddia": "hizli satir",
                "kaynaklar": [{"dosya": "README.md", "alinti": "HIZLI 7/7"}],
                "durum": "OLCULDU",
                "girdiler": ["veri"],
                "komut": HIZLI_KOMUT,
                "ayikla": "HIZLI (\\d+/\\d+)",
                "beklenen": "7/7",
            },
            {
                "id": "IDD-02",
                "iddia": "agir dogrula",
                "kaynaklar": [{"dosya": "README.md", "alinti": "AGIR 3/3"}],
                "durum": "OLCULDU",
                "girdiler": ["tools/dogrula.py"],
                "komut": AGIR_DOGRULA,
                "ayikla": "AGIR (\\d+/\\d+)",
                "beklenen": "3/3",
            },
            {
                "id": "IDD-03",
                "iddia": "agir mutasyon",
                "kaynaklar": [{"dosya": "README.md", "alinti": "AGIR 3/3"}],
                "durum": "OLCULDU",
                "girdiler": ["tools/mutasyon_bataryasi.py"],
                "komut": AGIR_MUTASYON,
                "ayikla": "AGIR (\\d+/\\d+)",
                "beklenen": "3/3",
            },
        ]
    }


def _girdi_ozeti(kok, rel):
    p = kok / rel
    if p.is_file():
        return hashlib.sha256(p.read_bytes()).hexdigest()
    h = hashlib.sha256()
    for f in sorted(p.rglob("*")):
        if (not f.is_file() or "__pycache__" in f.parts
                or f.suffix == ".pyc" or f.name == ".DS_Store"):
            continue
        h.update(f.relative_to(p).as_posix().encode("utf-8") + b"\x00")
        h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def _girdi_ozet_haritasi(kok, defter, idler=None):
    return {
        k["id"]: {g: _girdi_ozeti(kok, g) for g in k["girdiler"]}
        for k in defter["iddialar"]
        if k["durum"] == "OLCULDU" and (not idler or k["id"] in idler)
    }


def _girdi_haritasi(defter):
    harita = {}
    for k in defter["iddialar"]:
        if k["durum"] != "OLCULDU":
            continue
        for g in k["girdiler"]:
            harita.setdefault(g, []).append(k["id"])
    return harita


def _hizli_kanit(kok, defter):
    harita = _girdi_ozet_haritasi(kok, defter, {"IDD-01"})
    return {
        "zaman": "2026-11-27T19:15:00Z",
        "girdi_haritasi": _girdi_haritasi(defter),
        "olcumler": {
            "IDD-01": {
                "komut": HIZLI_KOMUT,
                "rc": 0,
                "ham": "HIZLI 7/7",
                "deger": "7/7",
                "girdi_sha256": harita["IDD-01"],
            }
        }
    }


def _tam_kanit(kok, defter):
    kanit = _hizli_kanit(kok, defter)
    harita = _girdi_ozet_haritasi(kok, defter)
    for eid, komut in (("IDD-02", AGIR_DOGRULA),
                       ("IDD-03", AGIR_MUTASYON)):
        kanit["olcumler"][eid] = {
            "komut": komut,
            "rc": 0,
            "ham": "AGIR 3/3",
            "deger": "3/3",
            "girdi_sha256": harita[eid],
        }
    return kanit


def _sahte_agir(kok, ad):
    _yaz(kok / "tools" / (ad + ".py"),
         "from pathlib import Path\n"
         "Path(__file__).with_name('%s.marker').write_text('x')\n"
         "print('AGIR 3/3')\n" % ad)


def _kapsam_kok(gecici, ad, metin, istisna=None, dahil=None):
    kok = Path(gecici) / ad
    (kok / "tools").mkdir(parents=True)
    shutil.copy2(ARAC, kok / "tools" / "iddia.py")
    _kapi_modulu(kok)
    _yaz(kok / "README.md", metin)
    _ozet_yaz(kok)
    _yaz(kok / "veri" / "deger.txt", "deger=7\n")
    defter = _defter(kok)
    defter["kapsam"] = {"dahil": dahil or ["README.md"],
                        "sayisal_istisna": istisna or []}
    _json_yaz(kok / "tools" / "iddia_defteri.json", defter)
    _sahte_agir(kok, "dogrula")
    _sahte_agir(kok, "mutasyon_bataryasi")
    _json_yaz(_kanit_yolu(kok, defter), _hizli_kanit(kok, defter))
    return kok


def _hazirla(kok):
    (kok / "tools").mkdir(parents=True)
    shutil.copy2(ARAC, kok / "tools" / "iddia.py")
    _kapi_modulu(kok)
    _yaz(kok / "README.md", "HIZLI 7/7\nAGIR 3/3\n")
    _ozet_yaz(kok)
    _yaz(kok / "veri" / "deger.txt", "deger=7\n")
    defter = _defter(kok)
    _json_yaz(kok / "tools" / "iddia_defteri.json", defter)
    _sahte_agir(kok, "dogrula")
    _sahte_agir(kok, "mutasyon_bataryasi")
    _json_yaz(_kanit_yolu(kok, defter), _hizli_kanit(kok, defter))


def _calistir(kok, *argumanlar):
    return subprocess.run(
        [sys.executable, str(kok / "tools" / "iddia.py")] + list(argumanlar),
        cwd=str(kok), capture_output=True, text=True, timeout=60)


def _cikti(r):
    return (r.stdout or "") + (r.stderr or "")


def _satir(cikti, eid):
    return next((s for s in cikti.splitlines() if eid in s), "")


def main():
    hatalar = []
    toplam = 0

    def bekle(ad, kosul, ayrinti=""):
        nonlocal toplam
        toplam += 1
        if kosul:
            print("PASS  " + ad)
        else:
            print("FAIL  " + ad)
            if ayrinti:
                print("      " + ayrinti.replace("\n", "\n      ")[-1800:])
            hatalar.append(ad)

    with tempfile.TemporaryDirectory(prefix="iddia-hizli-") as gecici:
        kok = Path(gecici) / "kok"
        _hazirla(kok)

        r = _calistir(kok, "--hizli")
        cikti = _cikti(r)
        bekle("hizli kosu rc=0", r.returncode == 0, cikti)
        bekle("hizli satir olculdu",
              _satir(cikti, "IDD-01").lstrip().startswith("PASS"), cikti)
        bekle("agir dogrula satiri ATLANDI",
              _satir(cikti, "IDD-02").lstrip().startswith("ATLANDI"), cikti)
        bekle("agir mutasyon satiri ATLANDI",
              _satir(cikti, "IDD-03").lstrip().startswith("ATLANDI"), cikti)
        bekle("hizli kosu agir dogrula komutunu kosmadi",
              not (kok / "tools" / "dogrula.marker").exists(), cikti)
        bekle("hizli kosu agir mutasyon komutunu kosmadi",
              not (kok / "tools" / "mutasyon_bataryasi.marker").exists(), cikti)
        bekle("ozet atlananlari ayri saydi",
              "atlandi=2" in cikti and "HIZLI — 1/1" in cikti, cikti)

        temel = "HIZLI 7/7\nAGIR 3/3\n"

        # --iz: tek kayit izi; diger satirlarin eksik kaniti bu izi kilitlemez.
        r = _calistir(kok, "--iz", "IDD-01")
        cikti = _cikti(r)
        bekle("--iz tek kayit rc=0", r.returncode == 0, cikti)
        for etiket in ("ATLAS — IDDIA IZI", "defter    :", "kaynak    :",
                       "komut     :", "ham kanit :", "guncel    :",
                       "HUKUM: PASS"):
            bekle("--iz ciktisinda %s var" % etiket.strip(),
                  etiket in cikti, cikti)
        bekle("--iz kaynak satirini gosterdi", "README.md:1" in cikti, cikti)
        bekle("--iz yalniz secilen kaydi gosterdi", "IDD-02" not in cikti, cikti)
        bekle("--iz agir komutlari kosmadi",
              not (kok / "tools" / "dogrula.marker").exists()
              and not (kok / "tools" / "mutasyon_bataryasi.marker").exists(),
              cikti)

        r = _calistir(kok, "--iz=IDD-01")
        bekle("--iz= formu rc=0", r.returncode == 0, _cikti(r))

        r = _calistir(kok, "--iz", "IDD-99")
        cikti = _cikti(r)
        bekle("--iz bilinmeyen ID rc=2", r.returncode == 2, cikti)
        bekle("--iz bilinmeyen ID adlandirildi", "IDD-99" in cikti, cikti)

        kanit_yolu = _kanit_yolu(kok)
        once = kanit_yolu.read_bytes()
        r = _calistir(kok, "--iz", "IDD-01", "--yaz")
        bekle("--iz --yaz rc=2", r.returncode == 2, _cikti(r))
        bekle("--iz --yaz kaniti degistirmedi",
              kanit_yolu.read_bytes() == once, _cikti(r))

        # Bozuk ham kanit: komut guncel olsa da iz FAIL olmali.
        iz_bozuk = _kapsam_kok(gecici, "iz-bozuk", temel)
        bozuk_yolu = _kanit_yolu(iz_bozuk)
        bozuk = json.loads(bozuk_yolu.read_text(encoding="utf-8"))
        bozuk["olcumler"]["IDD-01"]["ham"] = "HIZLI 9/9"
        _json_yaz(bozuk_yolu, bozuk)
        r = _calistir(iz_bozuk, "--iz", "IDD-01")
        cikti = _cikti(r)
        bekle("--iz bozuk ham kanitta rc=1", r.returncode == 1, cikti)
        bekle("--iz bozuk ham kaniti adlandirdi",
              "HUKUM: FAIL" in cikti and "ham kanit" in cikti, cikti)

        # Ham kanit yoksa komut kosmadan fail-closed olmali.
        iz_yok = _kapsam_kok(gecici, "iz-yok", temel)
        yok_yolu = _kanit_yolu(iz_yok)
        yok = json.loads(yok_yolu.read_text(encoding="utf-8"))
        yok["olcumler"].pop("IDD-01")
        _json_yaz(yok_yolu, yok)
        r = _calistir(iz_yok, "--iz", "IDD-01")
        cikti = _cikti(r)
        bekle("--iz eksik ham kanitta rc=2", r.returncode == 2, cikti)
        bekle("--iz eksik ham kaniti adlandirdi",
              "ham kanit yok" in cikti, cikti)

        # Tam kosu hala fail-closed: agir kanit eksikse rc=2, komut kosmaz.
        r = _calistir(kok)
        cikti = _cikti(r)
        bekle("tam kosu eksik agir kanitta rc=2", r.returncode == 2, cikti)
        bekle("tam kosu eksik kaniti adlandirdi",
              "ham kanit yok" in cikti and "IDD-02" in cikti
              and "IDD-03" in cikti, cikti)

        # Kanit tamamsa varsayilan kosu iki agir komutu da kosar.
        _json_yaz(_kanit_yolu(kok), _tam_kanit(kok, _defter_oku(kok)))
        r = _calistir(kok)
        cikti = _cikti(r)
        bekle("tam kosu tam kanitta rc=0", r.returncode == 0, cikti)
        bekle("tam kosu agir komutlari kostu",
              (kok / "tools" / "dogrula.marker").exists()
              and (kok / "tools" / "mutasyon_bataryasi.marker").exists(),
              cikti)

        # Kismi anlik goruntu tam kaniti silmemeli.
        kanit_yolu = _kanit_yolu(kok)
        once = kanit_yolu.read_bytes()
        r = _calistir(kok, "--yaz", "--hizli")
        bekle("--yaz --hizli rc=2", r.returncode == 2, _cikti(r))
        bekle("--yaz --hizli kanit dosyasini degistirmedi",
              kanit_yolu.read_bytes() == once, _cikti(r))

        # Basarili --yaz, kaniti defterdeki olcum_dosyasi alanina yazar.
        r = _calistir(kok, "--yaz")
        cikti = _cikti(r)
        bekle("--yaz defterdeki kanit yolunu kullandi",
              r.returncode == 0
              and "HAM KANIT YAZILDI:" in cikti
              and str(kanit_yolu.relative_to(kok)) in cikti
              and kanit_yolu.is_file(), cikti)

        # Yalniz agir satir secilirse hizli kipte olculecek sey yoktur.
        for marker in ("dogrula.marker", "mutasyon_bataryasi.marker"):
            (kok / "tools" / marker).unlink(missing_ok=True)
        r = _calistir(kok, "--hizli", "--sadece", "IDD-02")
        cikti = _cikti(r)
        bekle("yalniz agir secimde rc=2", r.returncode == 2, cikti)
        bekle("yalniz agir secimde OLCULMEDI",
              "HUKUM: OLCULMEDI" in cikti, cikti)
        bekle("yalniz agir secimde komut kosmadi",
              not (kok / "tools" / "dogrula.marker").exists(), cikti)

        # --- OLCUM DOSYASI: defter ham kanit yolunu tek basina tasir.
        ozet_drift = _kapsam_kok(gecici, "ozet-drift", temel)
        _ozet_yaz(ozet_drift, OZET.replace("olculdu=3", "olculdu=2"))
        r = _calistir(ozet_drift, "--hizli")
        bekle("ozet drift rc=2", r.returncode == 2, _cikti(r))
        bekle("ozet drift adlandirilir", "ozet drift" in _cikti(r), _cikti(r))

        ozet_yok = _kapsam_kok(gecici, "ozet-yok", temel)
        (ozet_yok / "docs" / "IDDIA-OZET.md").unlink()
        r = _calistir(ozet_yok, "--hizli")
        bekle("ozet blogu yoksa rc=2", r.returncode == 2, _cikti(r))
        yanlis_yol = _kapsam_kok(gecici, "olcum-yolu-yanlis", temel)
        defter_yolu = yanlis_yol / "tools" / "iddia_defteri.json"
        d = json.loads(defter_yolu.read_text(encoding="utf-8"))
        d["olcum_dosyasi"] = "tools/baska.json"
        _json_yaz(defter_yolu, d)
        r = _calistir(yanlis_yol, "--hizli")
        bekle("yanlis olcum_dosyasi rc=2", r.returncode == 2, _cikti(r))
        bekle("yanlis olcum_dosyasi adlandirilir",
              "olcum_dosyasi" in _cikti(r), _cikti(r))

        eksik_yol = _kapsam_kok(gecici, "olcum-yolu-eksik", temel)
        defter_yolu = eksik_yol / "tools" / "iddia_defteri.json"
        d = json.loads(defter_yolu.read_text(encoding="utf-8"))
        d.pop("olcum_dosyasi")
        _json_yaz(defter_yolu, d)
        r = _calistir(eksik_yol, "--hizli")
        bekle("eksik olcum_dosyasi rc=2", r.returncode == 2, _cikti(r))

        # --- KAPSAM KAPISI: sayisal iddia defterde ya da gerekceli istisnada.
        kirli = _kapsam_kok(gecici, "kapsam-eksik",
                            temel + "YENI 42 vaka\n")
        r = _calistir(kirli, "--hizli")
        cikti = _cikti(r)
        bekle("kapsamsiz iddia rc=2", r.returncode == 2, cikti)
        bekle("kapsamsiz iddia dosya:satir ve jeton basar",
              "README.md:3" in cikti and "'42'" in cikti, cikti)
        bekle("kapsamsiz iddia HUKUM KAPSAM BOZUK",
              "HUKUM: KAPSAM BOZUK" in cikti, cikti)

        # Sozlukte olmayan olcum adlari da varsayilan-redde yakalanir:
        # "agents" / "phases" OLCUM_SOZCUK listesinde yok; yine de kirmizi.
        agents = _kapsam_kok(gecici, "kapsam-agents",
                             temel + "SISTEM 12 agents\n")
        r = _calistir(agents, "--hizli")
        cikti = _cikti(r)
        bekle("sozluk disi 12 agents rc=2", r.returncode == 2, cikti)
        bekle("12 agents jetonu ve satiri adlandirilir",
              "README.md:3" in cikti and "'12'" in cikti, cikti)
        bekle("12 agents HUKUM KAPSAM BOZUK",
              "HUKUM: KAPSAM BOZUK" in cikti, cikti)

        phases = _kapsam_kok(gecici, "kapsam-phases",
                             temel + "AKIS 5 phases\n")
        r = _calistir(phases, "--hizli")
        cikti = _cikti(r)
        bekle("sozluk disi 5 phases rc=2", r.returncode == 2, cikti)
        bekle("5 phases jetonu ve satiri adlandirilir",
              "README.md:3" in cikti and "'5'" in cikti, cikti)
        bekle("5 phases HUKUM KAPSAM BOZUK",
              "HUKUM: KAPSAM BOZUK" in cikti, cikti)

        istisnali = _kapsam_kok(
            gecici, "kapsam-istisna", temel + "YENI 42 vaka\n",
            [{"desen": "YENI 42 vaka", "neden": "test istisnasi"}])
        r = _calistir(istisnali, "--hizli")
        cikti = _cikti(r)
        bekle("gerekceli istisna rc=0", r.returncode == 0, cikti)
        bekle("istisna sayaci basildi", "istisnada=1" in cikti, cikti)

        olu = _kapsam_kok(gecici, "kapsam-olu", temel,
                          [{"desen": "YOK 99 vaka", "neden": "olu"}])
        r = _calistir(olu, "--hizli")
        bekle("olu istisna rc=2", r.returncode == 2, _cikti(r))
        bekle("olu istisna adlandirilir", "olu istisna" in _cikti(r), _cikti(r))

        gerekcesiz = _kapsam_kok(
            gecici, "kapsam-gerekcesiz", temel + "YENI 42 vaka\n",
            [{"desen": "YENI 42 vaka"}])
        r = _calistir(gerekcesiz, "--hizli")
        bekle("gerekcesiz istisna rc=2", r.returncode == 2, _cikti(r))

        genis = _kapsam_kok(
            gecici, "kapsam-genis", temel + "YENI 42 vaka\n",
            [{"desen": ".*", "neden": "her sey"}])
        r = _calistir(genis, "--hizli")
        bekle("genis istisna rc=2", r.returncode == 2, _cikti(r))
        bekle("genis istisna adlandirilir", "cok genis" in _cikti(r), _cikti(r))

        cok_satir = _kapsam_kok(
            gecici, "kapsam-cok-satir",
            temel + "A 1 vaka\nB 2 vaka\nC 3 vaka\nD 4 vaka\n",
            [{"desen": "vaka", "neden": "dort satir"}])
        r = _calistir(cok_satir, "--hizli")
        bekle("dort satiri kapsayan istisna rc=2",
              r.returncode == 2 and "cok genis" in _cikti(r), _cikti(r))

        eksik_dosya = _kapsam_kok(
            gecici, "kapsam-dosya", temel,
            dahil=["README.md", "docs/YOK.md"])
        r = _calistir(eksik_dosya, "--hizli")
        bekle("kapsam disi dosya yoksa rc=2", r.returncode == 2, _cikti(r))
        bekle("eksik kapsam dosyasi adlandirilir",
              "docs/YOK.md" in _cikti(r), _cikti(r))

        # --- GIRDI HARITASI: olcumden sonra degisen girdi tam kosuyu durdurur.
        girdi_kok = _kapsam_kok(gecici, "girdi-bayat", temel)
        _json_yaz(_kanit_yolu(girdi_kok),
                  _tam_kanit(girdi_kok, _defter_oku(girdi_kok)))
        for ad in ("hizli.marker", "dogrula.marker",
                   "mutasyon_bataryasi.marker"):
            (girdi_kok / ad).unlink(missing_ok=True)
        (girdi_kok / "veri" / "deger.txt").write_text(
            "deger=9\n", encoding="utf-8")
        r = _calistir(girdi_kok)
        cikti = _cikti(r)
        bekle("degisen girdi tam kosuda rc=2", r.returncode == 2, cikti)
        bekle("degisen girdi IDD-01 ile adlandirildi",
              "GIRDI BAYAT" in cikti and "IDD-01" in cikti
              and "veri" in cikti, cikti)
        bekle("degisen girdi HUKUM BAYAT", "HUKUM: BAYAT" in cikti, cikti)
        bekle("bayat girdide hicbir komut kosmadi",
              not (girdi_kok / "hizli.marker").exists()
              and not (girdi_kok / "dogrula.marker").exists()
              and not (girdi_kok / "mutasyon_bataryasi.marker").exists(),
              cikti)

        r = _calistir(girdi_kok, "--iz", "IDD-01")
        cikti = _cikti(r)
        bekle("--iz bayat girdide rc=2", r.returncode == 2, cikti)
        bekle("--iz bayat girdiyi adlandirdi",
              "HUKUM: BAYAT" in cikti and "veri" in cikti, cikti)
        bekle("--iz bayat girdide komut kosmadi",
              not (girdi_kok / "hizli.marker").exists(), cikti)

        r = _calistir(girdi_kok, "--yaz")
        bekle("--yaz degisen girdiyi tazeledi", r.returncode == 0, _cikti(r))
        r = _calistir(girdi_kok)
        bekle("tazelenen girdiyle tam kosu rc=0", r.returncode == 0, _cikti(r))

        # Girdi dosyasi kaybolursa sema fail-closed olmali.
        eksik_girdi = _kapsam_kok(gecici, "girdi-eksik", temel)
        (eksik_girdi / "tools" / "dogrula.py").unlink()
        r = _calistir(eksik_girdi, "--hizli")
        cikti = _cikti(r)
        bekle("eksik girdi dosyasi rc=2", r.returncode == 2, cikti)
        bekle("eksik girdi dosyasi adlandirildi",
              "girdi yok" in cikti and "tools/dogrula.py" in cikti, cikti)

        # Sahte ozet: icerik degismese de kayitli hash uymuyorsa BAYAT.
        sahte = _kapsam_kok(gecici, "girdi-sahte", temel)
        _json_yaz(_kanit_yolu(sahte),
                  _tam_kanit(sahte, _defter_oku(sahte)))
        sahte_yolu = _kanit_yolu(sahte)
        sahte_veri = json.loads(sahte_yolu.read_text(encoding="utf-8"))
        sahte_veri["olcumler"]["IDD-01"]["girdi_sha256"]["veri"] = "0" * 64
        _json_yaz(sahte_yolu, sahte_veri)
        r = _calistir(sahte)
        cikti = _cikti(r)
        bekle("sahte girdi ozeti rc=2", r.returncode == 2, cikti)
        bekle("sahte girdi ozeti BAYAT", "HUKUM: BAYAT" in cikti, cikti)

        # --hizli komutu kosmasa da agir satirin girdisini denetler.
        agir_bayat = _kapsam_kok(gecici, "agir-bayat", temel)
        _json_yaz(_kanit_yolu(agir_bayat),
                  _tam_kanit(agir_bayat, _defter_oku(agir_bayat)))
        (agir_bayat / "tools" / "dogrula.py").write_text(
            "print('AGIR 3/3')\n", encoding="utf-8")
        for ad in ("hizli.marker", "dogrula.marker",
                   "mutasyon_bataryasi.marker"):
            (agir_bayat / ad).unlink(missing_ok=True)
        r = _calistir(agir_bayat, "--hizli")
        cikti = _cikti(r)
        bekle("--hizli agir girdi bayatligini gorur", r.returncode == 2, cikti)
        bekle("--hizli agir girdiyi IDD-02 ile adlandirir",
              "GIRDI BAYAT" in cikti and "IDD-02" in cikti
              and "tools/dogrula.py" in cikti, cikti)
        bekle("--hizli bayatta komut kosmaz",
              not (agir_bayat / "dogrula.marker").exists()
              and not (agir_bayat / "mutasyon_bataryasi.marker").exists(),
              cikti)

        # --yaz, komut kendi girdisini degistirdiyse kaniti yazmaz.
        yaz_degisim = _kapsam_kok(gecici, "yaz-degisim", temel)
        d = _defter_oku(yaz_degisim)
        d["iddialar"][0]["komut"] = [
            "{py}", "-c",
            "import pathlib; "
            "pathlib.Path('veri/deger.txt').write_text('deger=9\\n'); "
            "print('HIZLI 7/7')"]
        _json_yaz(yaz_degisim / "tools" / "iddia_defteri.json", d)
        kanit_once = _kanit_yolu(yaz_degisim).read_bytes()
        r = _calistir(yaz_degisim, "--yaz")
        cikti = _cikti(r)
        bekle("--yaz girdi degisimini yakalar", r.returncode == 2, cikti)
        bekle("--yaz girdi degisimini adlandirir",
              "olcum sirasinda degisti" in cikti and "IDD-01" in cikti, cikti)
        bekle("--yaz degisimde kaniti yazmaz",
              _kanit_yolu(yaz_degisim).read_bytes() == kanit_once, cikti)

        # Ust duzey girdi haritasi defterin tersiyle birebir olmali.
        harita = _kapsam_kok(gecici, "harita-eksik", temel)
        _json_yaz(_kanit_yolu(harita),
                  _tam_kanit(harita, _defter_oku(harita)))
        harita_yolu = _kanit_yolu(harita)
        harita_veri = json.loads(harita_yolu.read_text(encoding="utf-8"))
        harita_veri["girdi_haritasi"].pop("veri")
        _json_yaz(harita_yolu, harita_veri)
        r = _calistir(harita)
        cikti = _cikti(r)
        bekle("eksik girdi haritasi rc=2", r.returncode == 2, cikti)
        bekle("eksik girdi haritasi adlandirilir",
              "girdi_haritasi" in cikti, cikti)

    if hatalar:
        print("\nIDDIA OZ-TEST: FAIL — %d/%d" % (len(hatalar), toplam))
        return 1
    print("\nIDDIA OZ-TEST: PASS — %d/%d" % (toplam, toplam))
    return 0


if __name__ == "__main__":
    sys.exit(main())
