# Kanit borcu sicili

Kaynak: `tools/iddia_defteri.json`; uretici `tools/borc.py` (uretilmis dosya; elle duzenlenmez).

Bu sicil yalnizca `BEYAN`, `OLCULMEDI` ve `AG_GEREKLI` satirlarini gosterir; `OLCULDU` satirlari kanit borcu sayilmaz.

Her satir icin son inceleme tarihi ve inceleme omru birlikte tutulur. Son gecerlilik = `son_inceleme + omur_gun`. `make borc` bugunu bu tarihle karsilastirir; suresi gecen tek satir rc=1 ile kirmizidir.

| Olcum | Deger |
|---|---|
| Borc satiri | 13 |
| BEYAN | 11 |
| OLCULMEDI | 1 |
| AG | 1 |

| ID | Durum | Iddia | Ilk kaynak | Gerekce | Son inceleme | Omur (gun) | Son gecerlilik |
|---|---|---|---|---|---|---|---|
| IDD-25 | AG | canli katalogda allowlist 9/9 gecerli | `README.tr.md` | models.dev canli katalogu; ag ister, varsayilan kosuda atlanir | 2026-11-27 | 30 | 2026-12-27 |
| IDD-26 | OLCULMEDI | yayin plani 225 dosya; parite 0 yeni / 0 degisen / 0 silinen | `README.tr.md` | tools/yayinla.py --lab dis lab yolunu ister; public klonda yeniden uretilemez | 2026-11-27 | 90 | 2027-02-25 |
| IDD-27 | BEYAN | make dogrula suresi 196 s | `README.tr.md` | 2026-11-24 macOS 27.2 arm64 Python 3.9.6 taze /tmp klonu olcumu; makineye bagli, kapida yeniden kosulmaz | 2026-11-24 | 90 | 2027-02-22 |
| IDD-28 | BEYAN | make mutasyon suresi 169 s | `README.tr.md` | ayni makine ve /tmp klonunda 2026-11-24 olcumu; makineye bagli | 2026-11-24 | 90 | 2027-02-22 |
| IDD-29 | BEYAN | ./demo suresi 1 s altinda | `README.tr.md` | ayni makine ve oturumda 2026-11-19 olcumu; makineye bagli | 2026-11-19 | 90 | 2027-02-17 |
| IDD-30 | BEYAN | ozel depo tarihcesi 924 commit | `docs/README.md` | ozel depo tarihcesi; bu public depoda yok, yeniden olculemez | 2026-11-27 | 90 | 2027-02-25 |
| IDD-31 | BEYAN | kok scripts/ 33 dosya (yayimlanmadi) | `docs/README.md` | kok scripts/ yayimlanmadi; sayi public agacta dogrulanamaz | 2026-11-27 | 90 | 2027-02-25 |
| IDD-32 | BEYAN | yerel tam katalog 390 model; katalogsuz KOD 170/174 | `docs/README.md` | 19 Kasim 2026 yerel makine olcumu; katalog icerigi makineye bagli | 2026-11-19 | 90 | 2027-02-17 |
| IDD-38 | BEYAN | yerel batarya maliyeti $0 (model cagrisi yok) | `README.tr.md` | maliyet iddiasi; model cagrisi yok — olcum degil tasarim beyani | 2026-11-27 | 180 | 2027-05-26 |
| IDD-45 | BEYAN | chmod 000 negatif kontrolu: FAIL incelenmedi=1 (onayli=0 · onaysiz=1) → PASS onayli=1/onaysiz=0 onay=2 → FAIL ONAY GEREKSIZ → PASS incelenmedi=0 (onayli=0 · onaysiz=0) onay=1 | `docs/README.md` | 21 Kasim 2026 yerel izin probu; dosya izinlerine bagli, kapida yeniden kosulmaz | 2026-11-21 | 90 | 2027-02-19 |
| IDD-46 | BEYAN | QUICKSTART yaklasik sureleri: dogrula 196 s, mutasyon 169 s | `docs/EN/QUICKSTART.md` | 2026-11-24 macOS 27.2 arm64 Python 3.9.6 taze /tmp klonu olcumu; dosya sistemi ve donanima bagli, kapida yeniden kosulmaz | 2026-11-24 | 90 | 2027-02-22 |
| IDD-50 | BEYAN | DENEME fiksturunde makale deseni taramasinda 0 eslesme | `docs/README.md` | 21 Kasim 2026 yerel desen taramasi; fikstur dondurulmus, kapida yeniden kosulmaz | 2026-11-21 | 90 | 2027-02-19 |
| IDD-51 | BEYAN | hero evidence line: 8/8 gate checks; 54/54 historical mutation baseline; 174/174 KOD self-tests | `README.en.md` | 54/54 is the earlier frozen mutation baseline, retained as a historical snapshot. Current HEAD measures 117/117 firing cases + 29/29 expected findings over 118 verified rules (93 firing-tested, 25 expected-finding-only; 146-case battery); 8/8 and 174/174 are current and measured by IDD-01/IDD-02. | 2026-11-27 | 90 | 2027-02-25 |
