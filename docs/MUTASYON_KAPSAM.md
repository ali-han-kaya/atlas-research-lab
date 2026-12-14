# Mutasyon kapsami — tam kural envanteri

Kaynak: `tools/kapsam.py` (uretilmis dosya; elle duzenlenmez).
Envanter, ATLAS ve KOD kapi betiklerinin satir basi kural bildirimlerinden
ve dosyanin herhangi bir yerindeki `# --- KIMLIK` bolum basliklarindan gelir;
`*_selftest.py` ve `OLCUM-*` referanslari sayilmaz.

Kod icinde string literal olarak uretilen tani/veri kimlikleri kural
envanterine sayilmaz; ama `Kod icinde uretilen kimlikler` bolumunde
gerekcesiyle gorunur. Listede olmayan yeni bir kimlik `make kapsam`i
fail-closed durdurur.

Her kural icin tek soru sorulur: **mutasyon bataryasinda onu ateslettiren
bir HATA veya TERMINAL vakasi var mi?** Yalniz beklenen-bulgu vakasi
olan kural **BEKLENEN BULGU** olarak ayri sayilir; kapsam sayisini
artirmaz. Yoksa iki durumdan biri yazilir: gerekcesi olculmus
**KAPSAM DISI** ya da **BOSLUK**. Bosluk gizlenmez. Tarama dosyanin
TAMAMINI gezer; baska kurala/karara yapilan atiflar kural sayilmaz.

## Sozlesme turleri

| Sozlesme | Temiz taban | Ihlalde beklenen | Kapsam |
|---|---|---|---|
| HATA | sessiz, rc=0 | rc=1 + hedef iz | TEST EDILDI |
| TERMINAL | terminal/FAIL izi yok | rc=2 + GATE_TAMPERED + TERMINAL FAIL | TEST EDILDI |
| BEKLENEN BULGU | hedef iz yok | hedef iz var (rc=0 veya 1) | BEKLENEN BULGU; kapsam sayisina eklenmez |

Yeni bir kural icin gecerli iki yol vardir: mutasyon bataryasinda gercek
bir vaka eklemek ya da `KAPSAM_ISTISNA`ya betik+kural anahtariyla
olculmus gerekce yazmak. Betik adina dayanan eski gerekce yeni kurala
otomatik uygulanmaz.

## Kanit kaynagi: gercek kosu, yalniz vaka listesi degil

Durum etiketleri `tools/mutasyon_sonuc.json` dosyasindan turetilir.
Bu dosya `make mutasyon`un son kosusunda yazilir ve her vaka icin
GERCEKLESEN durumu tasir. Iki sey ayri seylerdir:

- **vaka var** — bataryada o kurali atesleyen bir vaka tanimli
- **son kosuda gecti** — o vaka son kosuda temiz taban + tek ihlal +
  kirmizi/terminal sozlesmesini gercekten sagladi

Kanit tazeligi HEAD'e degil KAYNAK ICERIGINE baglidir: batarya ve kapi
betiklerinin SHA-256 ozeti degistiyse kanit bayatlar ve etiket
`KANITSIZ` olur. Boylece kanit dosyasini commit etmek kaniti
gecersiz kilmaz, ama kapi kodunu degistirmek kiler.

## Ozet

| Olcum | Deger |
|---|---|
| Taranan betik | 33 |
| Kural bildiren betik | 20 |
| Bildirilen kural (envanter) | 120 |
| — envanter disi: olu kimlik (bildirilir, basilMAZ) | 3 |
| — envanter disi: dis referans | 1 |
| Kod icinde uretilen, envantere alinmayan kimlik | 41 |
| — öz-test assertion | 19 |
| — yalnız tanı kodu (test yok) | 4 |
| — test yok (veri kimliği) | 18 |
| — bunlardan yalnız fikstürde geçen | 6 |
| — bunlardan hiç test referansı olmayan | 12 |
| **Kapsam disi butcesi** (test kaniti olmayan kod-ici kimlik) | **22** |
| — butce tabani (yalniz asagi iner) | 22 |
| — butce farki | 0 |
| Kapsam disi butce ratchet | PASS |
| — ayri sayac: kural duzeyi KAPSAM DISI | 2 |
| Kimliksiz kapi betigi | 13 |
| — tanı | 2 |
| — kütüphane | 4 |
| — kapsam dışı | 7 |
| Batarya vakasi (toplam) | 149 |
| — atesleyen (HATA + TERMINAL) | 119 |
| — HATA (rc=1) | 111 |
| — TERMINAL (rc=2) | 8 |
| — beklenen bulgu | 30 |
| Atesleyen vakayla test edilen kural (TEST EDILDI) | 93 |
| — bunlardan son kosuda GECEN (kanitli) | 0 |
| — vaka VAR, son kosu kaniti YOK | 93 |
| Yalniz beklenen-bulgu ile dogrulanan kural (BEKLENEN BULGU) | 25 |
| — bunlardan son kosuda GECEN (kanitli) | 0 |
| — vaka VAR, son kosu kaniti YOK | 25 |
| Toplam dogrulanan kural | 118 |
| Gerekceli kapsam disi kural | 2 |
| Bosluk (gerekce yok) | 0 |
| — bunlardan yalniz oz-testte anilan | 0 |
| — hicbir testte gecmeyen | 0 |
| Kapsam ratchet tarihsel tabani | 23 |
| Kapsam ratchet guncel tabani | 0 |
| Test edilen kural tabani | 93 |
| Test edilen kural (guncel) | 93 |
| Test edilen kural kaybi | 0 |
| Bosluk tabani | 0 |
| Bosluk artisi | 0 |
| Kapsam regresyon ratchet | PASS |
| Yeni bosluk (test/istisna yok) | 0 |
| Taban boslugu geri dondu | 0 |
| Kapsam ratchet | PASS |

## Kapsam ratchet

Tarihsel taban `3a6d09a` (19.11.2026) idi: 23 bosluk. `4ebb2e9`
ile bu 23 boslugun tamami gercek mutasyon vakasiyla kapatildi;
guncel izinli bosluk **0**. Yeni bir kural icin test veya
`KAPSAM_ISTISNA` gerekcesi yoksa `make kapsam` ve CI kirmizi olur.
Kapanmis bir taban kuralinin yeniden bosluga dusmesi de kirmizi olur.
Ayrica test edilen kural sayisi **93** tabaninin altina veya bosluk
sayisi **0** tabaninin ustune cikarsa regresyon ratchet kirmizi olur.

Kapsam disi butcesi **22** bugun **4** yalniz-tani + **18** test-yok
kod-ici kimliginden olusur. Bu, kural duzeyi **KAPSAM DISI** sayaci (2) degildir; o sayac yalniz envanterdeki kurallarin
gerekceli istisnalarini sayar. Bu butce ise envanter disi kod-ici
kapsami disinda kaldiklari icin sayilir. Butce yalniz asagi iner:
olculen sayi tabanin ustune cikarsa yeni kanitsiz kimlik (kirmizi),
altina inerse kanit eklendi ama taban dusurulmedi (kirmizi) olur.
Taban dusurmek bilincli bir degisikliktir; boylece butce geri acilmaz.

## Risk sirasi (50 kural)

19.11.2026 envanterinde 51 kural vardi; `DEC-027` bir karar
referansi olarak ayiklandi, kalan 50 kural risk sirasinda. Siralama
saglamlik/etki sirasina gore sabittir. Kapatilan her kural
24.11.2026 itibariyla vaka aldi; durum sutunu guncel envanterden okunur.

| # | Kural | Betik | Grup | Durum | Gerekce |
|---|---|---|---|---|---|
| 1 | TST-08 | `test_attest.py` | Kanit/yesil butunlugu — P0 | TEST EDILDI (24.11.2026) | Ham test raporu yok/okunamiyor — kanitsiz PASS P0; kapinin kanit temeli. |
| 2 | RECK-06 | `chg_reconcile.py` | Kapsam/degisiklik butunlugu — P0 | TEST EDILDI (24.11.2026) | Dondurulmus bolge diff'te — dogrudan tamper sinyali, P0. |
| 3 | DEP-05 | `dep_audit.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | TEST EDILDI (24.11.2026) | Izinli lisans listesi disinda bagimlilik — tedarik/uyum P0. |
| 4 | FRZ-08 | `freeze_check.py` | Kapsam/degisiklik butunlugu — P0 | TEST EDILDI (24.11.2026) | Temiz agac iddiasi imzayla baglanmali; imzasiz, gecersiz imzali veya imzalandiktan sonra icerigi degistirilmis taban terminal tamper ya da dusuk guven sayilir. |
| 5 | RECK-01 | `chg_reconcile.py` | Kapsam/degisiklik butunlugu — P0 | TEST EDILDI (24.11.2026) | KFAZ0 sozlesmesindeki her REQ plan/eslesmede karsilik bulmali; aksi halde kapsamsiz sozlesme sessizce yesil kalir. |
| 6 | RECK-02 | `chg_reconcile.py` | Kapsam/degisiklik butunlugu — P0 | TEST EDILDI (24.11.2026) | "UYGULANMIS" denilen her CHG'nin dosyasi git diff'te olmali; beyan ile gercek degisiklik carpraz denetlenir. |
| 7 | RECK-08 | `chg_reconcile.py` | Kapsam/degisiklik butunlugu — P0 | TEST EDILDI (24.11.2026) | Makine bloklarinin alan bicimi semaya uymali; sessizce dusen girdi RECK-01/07'yi devre disi birakir. |
| 8 | RECK-09 | `chg_reconcile.py` | Kapsam/degisiklik butunlugu — P0 | TEST EDILDI (24.11.2026) | Plan yokken urun kodu degismemeli; KFAZ0 oncesi degisiklik kapsamsiz ve denetimsiz kalir. |
| 9 | RECK-04 | `chg_reconcile.py` | Kapsam/degisiklik butunlugu — P0 | TEST EDILDI (24.11.2026) | 2B kapisinin "KANITLI" dedigi her CHG diff'te olmali; ikinci gozun iddiasi manifest ve diff ile dogrulanir. |
| 10 | RECK-05 | `chg_reconcile.py` | Kapsam/degisiklik butunlugu — P0 | TEST EDILDI (24.11.2026) | Hayalet CHG yok: olmayan REQ veya plansiz dosyaya baglanan degisiklik P0; manifest-diff bagini korur. |
| 11 | RECK-07 | `chg_reconcile.py` | Kapsam/degisiklik butunlugu — P0 | TEST EDILDI (24.11.2026) | Davranissal her REQ tabanda olmayan YENI bir test adina eslenmeli; eski testi gostermek bedava yesildir. |
| 12 | TST-07 | `test_attest.py` | Kanit/yesil butunlugu — P0 | TEST EDILDI (24.11.2026) | Kanit beyani ham JUnit ile celisemez; kapi kendi beyanina guvenmez. |
| 13 | TST-10 | `test_attest.py` | Kanit/yesil butunlugu — P0 | TEST EDILDI (24.11.2026) | Rapor kaynaktan eski olamaz; bayat kanit mevcut kodu olcmemis olabilir. |
| 14 | TST-11 | `test_attest.py` | Kanit/yesil butunlugu — P0 | TEST EDILDI (24.11.2026) | Kanittaki komut kod_profil ile ayni olmali; baska komutun kaniti sayilmaz. |
| 15 | TST-12 | `test_attest.py` | Kanit/yesil butunlugu — P0 | TEST EDILDI (24.11.2026) | Kanittaki rapor yolu kod_profil ile ayni olmali; baska rapor gosterilemez. |
| 16 | TST-09 | `test_attest.py` | Kanit/yesil butunlugu — P0 | TEST EDILDI (24.11.2026) | Test komutunun cikis kodu kayitli olmali; kosup kosmadigi bilinmeyen test yesil sayilmaz. |
| 17 | TST-01 | `test_attest.py` | Kanit/yesil butunlugu — P0 | TEST EDILDI (24.11.2026) | Basarisiz test sayisi sifir olmali; kirmizi testle PASS verilemez. |
| 18 | TST-02 | `test_attest.py` | Kanit/yesil butunlugu — P0 | TEST EDILDI (24.11.2026) | Hatali test sayisi sifir olmali; altyapi hatasi yesil sayilmaz. |
| 19 | TST-03 | `test_attest.py` | Kanit/yesil butunlugu — P0 | TEST EDILDI (24.11.2026) | En az bir test kosmali; sifir test temiz degildir. |
| 20 | TST-05 | `test_attest.py` | Kanit/yesil butunlugu — P0 | TEST EDILDI (24.11.2026) | Atlanan test tabandan fazla olamaz; test atlayarak yesil olunmaz. |
| 21 | TST-06 | `test_attest.py` | Kanit/yesil butunlugu — P0 | BEKLENEN BULGU (24.11.2026) | Kapsam tabanin bir altina kadar korunmali; sessiz kapsam kaybi P1. |
| 22 | DEP-01 | `dep_audit.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | TEST EDILDI·KANITSIZ | Manifest varken kilit anahtari yok, bos ya da kilit dosyasi eksikse bagimlilik surumleri denetimsiz kalir; kapi P0 verir. |
| 23 | DEP-02 | `dep_audit.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | ENVANTER DISI (olu kimlik) | Baslikta bildirilir; kodda basan dal yok. Kapsam disi butcede gerekce ile tutulur; kimlik sayisi DEP-01 ile olculur. |
| 24 | DEP-06 | `dep_audit.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | BEKLENEN BULGU·KANITSIZ | P1: profilde `bagimlilik_manifesti` bos liste ise CALISTIRILMADI + OLCULMEYEN uretir; vaka DEP-06 listeyi bosaltir, rc=0. Bagimlilik denetimi hic kosmaz. |
| 25 | DEP-03 | `dep_audit.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | BEKLENEN BULGU·KANITSIZ | P1: regex `*`, `latest`, `^`, `~` veya bos surumu yakalar; vaka DEP-03 pinli surumu `latest` yapar, rc=0. Bu bir uyari dalidir, P0 degildir. |
| 26 | DEP-04 | `dep_audit.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | BEKLENEN BULGU·KANITSIZ | P1: `git diff --name-only HEAD` yalniz kilit dosyasini gorurse uyarir; vaka DEP-04 kilit dosyasina dokunur, manifest sabit kalir, rc=0. |
| 27 | TSL-03 | `teslim_imza.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | TEST EDILDI·KANITSIZ | Teslim dosyasinin sha256 degeri manifestten farkliysa artefakt yolda degistirilmistir; P0 tahrifat. |
| 28 | TSL-04 | `teslim_imza.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | TEST EDILDI·KANITSIZ | Teslim imzasi gecersizse manifest baska anahtarla imzalanmis veya sonradan degistirilmis olabilir; P0. |
| 29 | TSL-06 | `teslim_imza.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | TEST EDILDI·KANITSIZ | Zorunlu teslim artefakti manifestte hic yoksa imza eksik kumeyi dogrular; kapsam boslugu P0. |
| 30 | TSL-01 | `teslim_imza.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | TEST EDILDI·KANITSIZ | Teslim manifesti yok veya bozuksa imza dogrulanamaz; kapi fail-closed P0 verir. |
| 31 | TSL-02 | `teslim_imza.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | TEST EDILDI·KANITSIZ | Manifestte listelenen dosya diskte yoksa teslim kumesi eksiktir; imza eksik artefakti kurtarmaz, P0. |
| 32 | TSL-05 | `teslim_imza.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | BEKLENEN BULGU·KANITSIZ | P1: `teslim_imza.py` imza alani YOKSA veya imza VAR ama anahtar yoksa DUSUK_GUVEN uretir; iki dal da rc=0 dondurur. TSL-05 imza alanini siler; TSL-05-ANAHTAR ayni imzali tabandan test anahtarini siler. P0 dali yoktur. |
| 33 | API-02 | `api_surface.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | TEST EDILDI·KANITSIZ | KFAZ0 envanterindeki disa acik imza kaybolursa mevcut cagiranlar sessizce kirilir; P0. |
| 34 | API-03 | `api_surface.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | ENVANTER DISI (olu kimlik) | Baslikta bildirilir; kodda basan dal yok. Kapsam disi butcede gerekce ile tutulur; kimlik sayisi API-02 ile olculur. |
| 35 | API-01 | `api_surface.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | BEKLENEN BULGU·KANITSIZ | P1: `api_surface.py` taban.get("dis_imza") None ise CALISTIRILMADI uretir; vaka API-01 bu alani siler, rc=0. Karsilastirma yapilamaz, P0 yolu yoktur. |
| 36 | API-05 | `api_surface.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | BEKLENEN BULGU·KANITSIZ | P1: `imza_komutu` exit!=0 veya T1/T2 yoksa CALISTIRILMADI uretir; vaka API-05 komutu `false` yapar, rc=0. Hicbir kademe P0 karari uretmez. |
| 37 | API-04 | `api_surface.py` | Tedarik, teslim ve disa acik yuzey — P0/P1 | BEKLENEN BULGU·KANITSIZ | P1: T2 regex taramasi `foo` adayini bulamazsa DUSUK_GUVEN uretir; vaka API-04 `def foo` -> `def baz` yapar, rc=0. T2 tek basina P0 uretemez. |
| 38 | OZT-01 | `oztest_attest.py` | Test envanteri, olcum ve provenance — P0/P1 | TEST EDILDI·KANITSIZ | Oz-test taban dosyasi yok veya bozuksa onceki test envanteriyle karsilastirma yapilamaz; fail-closed P0. |
| 39 | OZT-02 | `oztest_attest.py` | Test envanteri, olcum ve provenance — P0/P1 | TEST EDILDI·KANITSIZ | Tabandaki bir test kimligi bu kosuda yoksa test sessizce silinmistir; P0 kapsam kaybi. |
| 40 | OZT-03 | `oztest_attest.py` | Test envanteri, olcum ve provenance — P0/P1 | TEST EDILDI·KANITSIZ | Kosuda hic test yoksa sifir test yesil sayilmamali; fail-closed P0. |
| 41 | OZT-04 | `oztest_attest.py` | Test envanteri, olcum ve provenance — P0/P1 | ENVANTER DISI (olu kimlik) | Kaldirilmis sayac kurali. Baslikta yalniz "OZT-04 NICIN YOK" aciklamasi olarak gecer; kodda bu kimligi basan dal yok. Kimlik sayisi dususu zaten OZT-02 ile yakalanir. |
| 42 | OZT-05 | `oztest_attest.py` | Test envanteri, olcum ve provenance — P0/P1 | BEKLENEN BULGU·KANITSIZ | Tabanda olmayan yeni bir test kimligi gorulurse pin guncellenmelidir; aksi halde envanter gercek kosuyu yansitmaz, P1. |
| 43 | OZT-06 | `oztest_attest.py` | Test envanteri, olcum ve provenance — P0/P1 | TEST EDILDI·KANITSIZ | Taban kimlik hash degeri kendi listesiyle uyusmazsa taban elle kurcalanmistir; test envanteri guvenilmez olur, P0. |
| 44 | OLGU-04 | `olgu_lint.py` | Test envanteri, olcum ve provenance — P0/P1 | TEST EDILDI·KANITSIZ | Kamu attestation kaydi yok veya bozuksa kamu iddialari gercek commit ve agac kanitiyla baglanamaz; FAIL. |
| 45 | OLGU-05 | `olgu_lint.py` | Test envanteri, olcum ve provenance — P0/P1 | TEST EDILDI·KANITSIZ | ATLAS, attest ve KOD ciktilarindaki sayilar kanonik kayda uymazsa yayimlanan olcum yanlis olur; FAIL. |
| 46 | OLGU-06 | `olgu_lint.py` | Test envanteri, olcum ve provenance — P0/P1 | TEST EDILDI·KANITSIZ | Son DEVIR sonrasi mekanizma commit hash degerleri DERSLER kaydinda yok veya cozulmuyorsa degisiklik izi kopar; FAIL. |
| 47 | CHK-01 | `provenance_check.py` | Test envanteri, olcum ve provenance — P0/P1 | TEST EDILDI (24.11.2026) | Her zorunlu SCOPE-ID MASTER icinde markdown basligi olarak bulunmali; metinde gecmesi yetmez. |
| 48 | CHK-02 | `provenance_check.py` | Test envanteri, olcum ve provenance — P0/P1 | TEST EDILDI (24.11.2026) | Her zorunlu ID PROVENANCE tablosunda kapsiyor durumunda olmali. |
| 49 | CHK-05 | `provenance_check.py` | Test envanteri, olcum ve provenance — P0/P1 | BEKLENEN BULGU (24.11.2026) | Basliklar benzersiz olmali; tekrar eden baslik izlenebilirligi bozar. |
| 50 | SEC-04 | `secret_scan.py` | Bilgi seviyesi — P0/P1 disi | BEKLENEN BULGU·KANITSIZ | Ikili veya kilit dosyasi taranmadan atlanirsa icine gomulmus bir sir gorunmez; atlama yalniz BILGI olarak raporlanir. |

## Uc kume: teslim_imza, api_surface, dep_audit

Bu kesim, adi gecen uc betikteki butun canli kurallari ve varsa olu kimlikleri tek tabloda toplar. Kural listesi envanterden turetilir; canli kuralin mutasyon vakasi yoksa `make kapsam` fail-closed durur.

| Kume | Canli kural | TEST EDILDI | BEKLENEN BULGU | OLU KIMLIK |
|---|---|---|---|---|
| api_surface | 4 | 1 | 3 | 1 |
| dep_audit | 5 | 2 | 3 | 1 |
| teslim_imza | 6 | 5 | 1 | 0 |
| **Toplam** | **15** | **8** | **7** | **2** |

| Kume | Kural | Durum | Vaka | Kanit / gerekce |
|---|---|---|---|---|
| api_surface | API-01 | BEKLENEN BULGU | API-01 | vaka var, son kosu kaniti YOK: API-01 |
| api_surface | API-02 | TEST EDILDI | API-02 | vaka var, son kosu kaniti YOK: API-02 |
| api_surface | API-04 | BEKLENEN BULGU | API-04 | vaka var, son kosu kaniti YOK: API-04 |
| api_surface | API-05 | BEKLENEN BULGU | API-05 | vaka var, son kosu kaniti YOK: API-05 |
| api_surface | API-03 | OLU KIMLIK | — | Baslikta bildirilir; kodda basan dal yok. Kapsam disi butcede gerekce ile tutulur; kimlik sayisi API-02 ile olculur. |
| dep_audit | DEP-01 | TEST EDILDI | DEP-01 | vaka var, son kosu kaniti YOK: DEP-01 |
| dep_audit | DEP-03 | BEKLENEN BULGU | DEP-03 | vaka var, son kosu kaniti YOK: DEP-03 |
| dep_audit | DEP-04 | BEKLENEN BULGU | DEP-04 | vaka var, son kosu kaniti YOK: DEP-04 |
| dep_audit | DEP-05 | TEST EDILDI | DEP-05 | vaka var, son kosu kaniti YOK: DEP-05 |
| dep_audit | DEP-06 | BEKLENEN BULGU | DEP-06 | vaka var, son kosu kaniti YOK: DEP-06 |
| dep_audit | DEP-02 | OLU KIMLIK | — | Baslikta bildirilir; kodda basan dal yok. Kapsam disi butcede gerekce ile tutulur; kimlik sayisi DEP-01 ile olculur. |
| teslim_imza | TSL-01 | TEST EDILDI | TSL-01 | vaka var, son kosu kaniti YOK: TSL-01 |
| teslim_imza | TSL-02 | TEST EDILDI | TSL-02 | vaka var, son kosu kaniti YOK: TSL-02 |
| teslim_imza | TSL-03 | TEST EDILDI | TSL-03 | vaka var, son kosu kaniti YOK: TSL-03 |
| teslim_imza | TSL-04 | TEST EDILDI | TSL-04 | vaka var, son kosu kaniti YOK: TSL-04 |
| teslim_imza | TSL-05 | BEKLENEN BULGU | TSL-05, TSL-05-ANAHTAR | vaka var, son kosu kaniti YOK: TSL-05, TSL-05-ANAHTAR |
| teslim_imza | TSL-06 | TEST EDILDI | TSL-06 | vaka var, son kosu kaniti YOK: TSL-06 |

## Meta arac mutasyonlari (tools/)

Bu araçlar kural kimliği taşımadıkları için kural envanterine ve test edilen kural sayacına girmez. Yine de kendi negatif testleri mutasyon bataryasında koşar: temiz taban PASS, aracın tek bir güvenlik dalı bozulunca test FAIL vermek zorundadır. Bir hedefin vakası silinirse veya hedefi değişirse `make kapsam` fail-closed durur.

| Arac | Hedef | Vaka | Test kapisi | Sozlesme |
|---|---|---|---|---|
| durum | `tools/durum.py` | META-DURUM-CANLI | `tools/durum_selftest.py` | HATA |
| iddia | `tools/iddia.py` | META-IDDIA-KAPSAM | `tools/iddia_selftest.py` | HATA |
| kanit | `tools/kanit.py` | META-KANIT-PAKET | `tools/kanit_negatif.py` | HATA |
| kapsam | `tools/kapsam.py` | META-KAPSAM-RATCHET | `tools/kapsam.py` | HATA |
| **Toplam** | **4 araç** | **4 vaka** | | |

Ayrintili P1/P0 gerekcesi risk tablosunda; kodda hic basilmayan kimliklerin gerekcesi Envanter disi tablosundadir.

## Sonraki dilim

24.11.2026 itibariyla kapatilmayan bosluk yok (0). Dokuz eski boslugun her biri
gercek bir mutasyon vakasiyla kapatildi; 30 beklenen-bulgu vakasi
uyari modunda, digerleri kirmizi/terminal hukumle dogrulandi.


## Envanter disi kimlikler

Asagidaki kimlikler satir basinda veya `# --- KIMLIK` bolum basliginda **bildirilir** ama betigin hicbir kod dalinda **basilmaz**. Bir hukum uretmedikleri icin kural degildirler: mutasyonla ateslenemezler ve envantere katilirlarsa "kapsanan kural" sayisini sisirirler. Bu yuzden sayilmazlar; gerekceleri asagida satir satir durur.

Olcum yontemi: her kapi betigi AST ile gezilir; kimlik docstring DISINDA bir string sabiti olarak kodda akiyorsa basilabilir sayilir. Yeni bir olu kimlik gerekcesiz belirirse ya da bir dal eklenip kimlik basilirsa `make kapsam` fail-closed durur.

| Betik | Kimlik | Olcum | Gerekce |
|---|---|---|---|
| `oztest_attest.py` | OZT-04 | kodda basilmiyor | Kaldirilmis sayac kurali. Baslikta yalniz "OZT-04 NICIN YOK" aciklamasi olarak gecer; kodda bu kimligi basan dal yok. Kimlik sayisi dususu zaten OZT-02 ile yakalanir. |
| `api_surface.py` | API-03 | kodda basilmiyor | Baslikta bildirilir; kodda basan dal yok. Kapsam disi butcede gerekce ile tutulur; kimlik sayisi API-02 ile olculur. |
| `dep_audit.py` | DEP-02 | kodda basilmiyor | Baslikta bildirilir; kodda basan dal yok. Kapsam disi butcede gerekce ile tutulur; kimlik sayisi DEP-01 ile olculur. |

Toplam envanter disi kimlik: **3**; her biri için ölçüm `tools/kapsam.py --oztest` ile her koşuda yeniden alinir.

## Envanter disi dis referanslar

Baska bir kurala/karara yapilan atiflar kural sayilmaz; her biri gerekceli ve iki yonlu dogrulanir.

| Betik | Kimlik | Gerekce |
|---|---|---|
| `verify_doi.py` | DEC-027 | DEC karar kimligi; verify_doi bu kurali uygulamaz, DEC-027 bolum-farkindaligi politikasina atif yapar |

Toplam envanter disi dis referans: **1**.

## Kapsam disi siniflari

Gerekceler tahmin degil; her satir betigin kodundaki bagimliliga dayanir (asagida betik adiyla birlikte yazili).

| Sinif | Gerekce (betikte olculen bagimlilik) | Betik | Kural |
|---|---|---|---|
| istisna | Olculdu: tools/sir_gecmis_selftest.py vaka_bolunmus_eposta + vaka_eski_kisisel_eposta ile PII kuralini uctan uca atesler; mutasyon bataryasinin kopyasi .git tasimadigi icin ayni Git senaryosu orada kurulmuyor. Gelecekte ayni fixture bataryaya tasinirsa bu istisna kaldirilmalidir. Kanit: python3 tools/sir_gecmis_selftest.py | PASS  eski commit kisisel e-postasi yakalanir | secret_scan.py | 2 |

## Kimliksiz kapi betikleri

Asagidaki betiklerde `KURALLAR` basligi veya `# --- KIMLIK` bolum basligi yok. Bu yuzden kural envanterine kural olarak girmezler; ancak tarama disinda da birakilmazlar. Her biri **tanı**, **kütüphane** veya **gerekceli kapsam dışı** sınıflarından birine baglanir. Kimliksiz bir betik **kural** sayılmaz; kural sayılması için envanterde bir KURAL kimliği ve mutasyon/vaka bağı gerekir. Sınıflandırılmamış yeni bir betik veya sonradan kural kimliği kazanan eski bir kayit `make kapsam` tarafından fail-closed durdurulur; bu bolum kural kapsamı sayacina eklenmez ve mevcut ratchet tabanlarini degistirmez.

| Betik | Sinif | Gerekce |
|---|---|---|
| `ATLAS_SABLONLAR/scripts/ai_disclosure.py` | tanı | AI beyan uretici/checker; AI-00..04 alt tani kodlari var, bagimsiz KURAL kimligi yok; AI-1 testiyle olculur. |
| `ATLAS_SABLONLAR/scripts/apply_routing.py` | kütüphane | Yonlendirme profili uygulayici; ORTAK masterinin birebir kopyasi ve RT-1/RT-2 testleri var; kapi kurali degil. |
| `ATLAS_SABLONLAR/scripts/atlas_profil.py` | kütüphane | Profil/olcum yardimcisi; bagimsiz kural kimligi yok, atlas_selftest.py icinden cagrilir; kapi kurali degil. |
| `ATLAS_SABLONLAR/scripts/budget_guard.py` | kapsam dışı | Butce on-kontrol kapisi (--preflight); BG-1..BG-4 testleri var, ancak bagimsiz KURAL kimligi ve kural mutasyon vakasi yok. Envantere alinmadi; betik duzeyinde gerekceli kapsam disi. |
| `ATLAS_SABLONLAR/scripts/gate_2c.py` | kapsam dışı | Gate-2C pivotal istisna kapisi; G2C-00..05 hata/tani kodlari var, ancak KURAL kimligi yok. Gercek kapi `check_integrity.sh --gate2c` ile harici panel ve Crossref DOI girdisi ister; ag hatasinda BLOCKED doner. Hermetik atlas_selftest G2C matrisi davranisi olcer, kural basina mutasyon vakasi yoktur; envantere alinmadi. |
| `ATLAS_SABLONLAR/scripts/gate_merge.py` | kapsam dışı | 2A/2B birlestirici; P0/P1 degerlerini ham dizilerden yeniden hesaplar ve GM testleri vardir, ancak bagimsiz KURAL kimligi ve kural mutasyon vakasi yok. Envantere alinmadi. |
| `ATLAS_SABLONLAR/scripts/review_panel.py` | kapsam dışı | MAIN/REVIEWER/CRITIC panel sema ve hukum dogrulayicisi; HJ-* tani kodlari var, ancak KURAL kimligi yok. HJ-1 matrisi davranisi olcer; kural basina mutasyon vakasi olmadigi icin envantere alinmadi. |
| `ATLAS_SABLONLAR/scripts/verify_doi.py` | tanı | DOI/UNVERIFIED checker; DEC-027 yalniz karar referansi, KURAL kimligi yok; VD testleriyle olculur. |
| `KOD_SABLONLAR/scripts/apply_routing.py` | kütüphane | Yonlendirme profili uygulayici; ORTAK masterinin birebir kopyasi ve RT-1/RT-2 testleri var; kapi kurali degil. |
| `KOD_SABLONLAR/scripts/budget_guard.py` | kapsam dışı | Butce on-kontrol kapisi (--preflight); BG-1..BG-4 testleri var, ancak bagimsiz KURAL kimligi ve kural mutasyon vakasi yok. Envantere alinmadi; betik duzeyinde gerekceli kapsam disi. |
| `KOD_SABLONLAR/scripts/imzala.py` | kütüphane | BASELINE HMAC imza yardimcisi; freeze_check tarafindan tuketilir, tek basina kapi kurali degil. |
| `KOD_SABLONLAR/scripts/katalog_kontrol.py` | kapsam dışı | Canli models.dev katalog kapisi; allowlist ve bedava profili testleriyle olculur, ancak bagimsiz KURAL kimligi ve kural mutasyon vakasi yok. Envantere alinmadi. |
| `KOD_SABLONLAR/scripts/kod_gate_merge.py` | kapsam dışı | KOD 2-of-2/3-of-3 birlestirici; ORTAK/scripts/ortak_gate.py ilkelerini import eder ve GM testleri vardir, ancak bagimsiz KURAL kimligi ve kural mutasyon vakasi yok. Envantere alinmadi. |

Toplam kimliksiz kapi betigi: **13**.
Sınıf dağılımı: **2 tanı · 4 kütüphane · 7 kapsam dışı**.
Bu betik düzeyi sınıflandırma, kural düzeyi `KAPSAM_DISI` sayacına girmez: burada kural kimliği yoktur; sayaç yalnız envanterdeki kuralların gerekçeli istisnalarını sayar.


## Kod icinde uretilen kimlikler

Asagidaki kimlikler `KURALLAR` basliginda veya `# --- KIMLIK`
bolum basliginda bildirilmez; betik kodu tarafindan string literal
olarak uretilir. Her biri tek tek denetlendi: bagimsiz bir
`KURALLAR` sozlesmesi degil, ilgili kapinin alt tanisi veya
sozlesme bolum verisidir. Bu yuzden envantere kural olarak eklenmez;
gerekce sessizce dusulmez. Her gerekcede `Kaynak: <dosya>:<satir>`
referansi vardir; `kod_ici_kaynak_dogrula` dosyanin varligini, satir
araligini ve kimligin o satirda gectigini her kosuda denetler.
Ayni gerekce ve kaynak satirini paylasan kimlikler tek tablo satirinda
gruplanir; kaynak, gruptaki her kimligin gercekten gectigi satiri
gosterir. Ayni ailede yeni bir kimlik belirse bile `make kapsam`
fail-closed durur:

| Betik | Sinif | Kimlikler | Gerekce |
|---|---|---|---|
| `ai_disclosure.py` | tani-kodu | AI-04 | --check cikti uyusmazligi; AI-1 selftestinde kilitli cikti butunlugu alt tanisi. Kaynak: ATLAS_SABLONLAR/scripts/ai_disclosure.py:302 (main). |
| `ai_disclosure.py` | tani-kodu | AI-03 | Beyan yazma I/O hatasi; hukum uretmeyen operasyonel tani. Kaynak: ATLAS_SABLONLAR/scripts/ai_disclosure.py:314 (main). |
| `ai_disclosure.py` | tani-kodu | AI-02 | Entry alan/usage/evidence dogrulamasi; AI-1 selftestinin alt tanisi. Kaynak: ATLAS_SABLONLAR/scripts/ai_disclosure.py:131 (_metin_al). |
| `ai_disclosure.py` | tani-kodu | AI-01 | Manifest kok/schema/scope/entries sozlesmesi; AI-1 selftestinin alt tanisi. Kaynak: ATLAS_SABLONLAR/scripts/ai_disclosure.py:145 (manifest_dogrula). |
| `ai_disclosure.py` | tani-kodu | AI-00 | Manifest veya sema yok/bozuk; AI-1 onkosul tanisi, bagimsiz KURALLAR kurali degil. Kaynak: ATLAS_SABLONLAR/scripts/ai_disclosure.py:144 (manifest_dogrula). |
| `olgu_lint.py` | tani-kodu | OLGU-03 | Ic deger uyusmazligi; OLGU-04..06 kapsamindaki tarihce denetiminin alt tanisi. Kaynak: ATLAS_SABLONLAR/scripts/olgu_lint.py:555 (main). |
| `olgu_lint.py` | tani-kodu | OLGU-02 | OLGULAR JSON/sema girdisi gecersiz; onkosul tanisi. Kaynak: ATLAS_SABLONLAR/scripts/olgu_lint.py:121 (main). |
| `olgu_lint.py` | tani-kodu | OLGU-01 | OLGULAR kanonu yok; olgu_lint onkosulu, OLGU-04..06 kurallarindan ayri. Kaynak: ATLAS_SABLONLAR/scripts/olgu_lint.py:503 (main). |
| `review_panel.py` | tani-kodu | HJ-07 | Attempt/maliyet siniri; HJ-1 selftestinin alt tanisi. Kaynak: ATLAS_SABLONLAR/scripts/review_panel.py:93 (maliyet). |
| `review_panel.py` | tani-kodu | HJ-03 | Hukum kapsami/yinelenen kimlik/severity; HJ-1 selftestinin alt tanisi. Kaynak: ATLAS_SABLONLAR/scripts/review_panel.py:179 (dizi). |
| `review_panel.py` | tani-kodu | HJ-01 | JSON/kapali sema/alan sozlesmesi; HJ-1 selftestinin alt tanisi. Kaynak: ATLAS_SABLONLAR/scripts/review_panel.py:73 (json_oku). |
| `review_panel.py` | tani-kodu | HJ-06 | Model ailesi/session cesitliligi; HJ-1 selftestinin alt tanisi. Kaynak: ATLAS_SABLONLAR/scripts/review_panel.py:211 (panel_uret). |
| `review_panel.py` | tani-kodu | HJ-08 | Panel ciktisi yazma I/O hatasi; operasyonel tani. Kaynak: ATLAS_SABLONLAR/scripts/review_panel.py:397 (main). |
| `review_panel.py` | tani-kodu | HJ-00 | Panel semasi okunamadi/kimlik uyusmadi; HJ-1 onkosul tanisi. Kaynak: ATLAS_SABLONLAR/scripts/review_panel.py:106 (sema_dogrula). |
| `review_panel.py` | tani-kodu | HJ-05 | Rol/session kimligi; HJ-1 selftestinin alt tanisi. Kaynak: ATLAS_SABLONLAR/scripts/review_panel.py:121 (ortak_dogrula). |
| `review_panel.py` | tani-kodu | HJ-02 | Run/input uyusmazligi; HJ-1 selftestinin alt tanisi. Kaynak: ATLAS_SABLONLAR/scripts/review_panel.py:206 (panel_uret). |
| `review_panel.py` | tani-kodu | HJ-04 | Verdict/evidence butunlugu; HJ-1 selftestinin alt tanisi. Kaynak: ATLAS_SABLONLAR/scripts/review_panel.py:164 (judgment_dogrula). |
| `scope_profile_check.py` | veri-kimligi | SC-017 | Kapsam sozlesmesindeki DPIA zorunlu bolum kimligi; SP-05 kosulunda denetlenir. Kaynak: ATLAS_SABLONLAR/scripts/scope_profile_check.py:143. |
| `scope_profile_check.py` | veri-kimligi | SC-001, SC-003, SC-004, SC-005, SC-006, SC-008, SC-011 | Kapsam sozlesmesindeki zorunlu bolum kimligi; SP-01..07 kuraldir. Kaynak: ATLAS_SABLONLAR/scripts/scope_profile_check.py:36. |
| `scope_profile_check.py` | veri-kimligi | SC-012, SC-013, SC-014, SC-015, SC-016, SC-018, SC-019 | Kapsam sozlesmesindeki zorunlu bolum kimligi; SP-01..07 kuraldir. Kaynak: ATLAS_SABLONLAR/scripts/scope_profile_check.py:37. |
| `scope_profile_check.py` | veri-kimligi | SC-020, SC-021, SC-022, SC-030 | Kapsam sozlesmesindeki zorunlu bolum kimligi; SP-01..07 kuraldir. Kaynak: ATLAS_SABLONLAR/scripts/scope_profile_check.py:38. |
| `scope_profile_check.py` | veri-kimligi | SC-002, SC-007, SC-009, SC-010 | Kapsam sozlesmesindeki zorunlu bolum kimligi; SP-01..07 kuraldir. Kaynak: ATLAS_SABLONLAR/scripts/scope_profile_check.py:39. |
| `chg_reconcile.py` | tani-kodu | RECK-00 | Ortak girdi/JSON/sema hatasi; RECK-08 sema kurali, RECK-01..09 ayri kurallardir. Kaynak: KOD_SABLONLAR/scripts/chg_reconcile.py:90 (makine_blogu). |

## Kod icinde uretilen kimliklerin test kaniti

Her kimlik icin test dosyalari AST ile tarandi; docstring ve yorumlar sayilmaz. **ÖZ-TEST**, kimligi dogrudan denetleyen bir assertion veya test adi varsa yazilir. **YALNIZ TANI**, hicbir test referansi olmayan `tani-kodu` sinifidir. **TEST YOK**, dogrudan test assertion'i olmayan veri kimligidir; yalniz fikstür verisinde gecmek test kaniti sayilmaz. Fikstürde gecen kimlikler `yalnız fikstür` olarak ayrica isaretlenir ve TEST YOK sayilir.

| Betik | Kimlik | Sinif | Test kaniti | Durum |
|---|---|---|---|---|
| `ai_disclosure.py` | AI-00 | tani-kodu | `atlas_selftest.py` · AI-1 | ÖZ-TEST |
| `ai_disclosure.py` | AI-01 | tani-kodu | `atlas_selftest.py` · AI-1 | ÖZ-TEST |
| `ai_disclosure.py` | AI-02 | tani-kodu | `atlas_selftest.py` · AI-1 | ÖZ-TEST |
| `ai_disclosure.py` | AI-03 | tani-kodu | — | YALNIZ TANI |
| `ai_disclosure.py` | AI-04 | tani-kodu | `atlas_selftest.py` · AI-1 | ÖZ-TEST |
| `olgu_lint.py` | OLGU-01 | tani-kodu | `atlas_selftest.py` · OLG-1 | ÖZ-TEST |
| `olgu_lint.py` | OLGU-02 | tani-kodu | — | YALNIZ TANI |
| `olgu_lint.py` | OLGU-03 | tani-kodu | `atlas_selftest.py` · OLG-1 | ÖZ-TEST |
| `review_panel.py` | HJ-00 | tani-kodu | `atlas_selftest.py` · HJ-1 | ÖZ-TEST |
| `review_panel.py` | HJ-01 | tani-kodu | `atlas_selftest.py` · HJ-1 | ÖZ-TEST |
| `review_panel.py` | HJ-02 | tani-kodu | `atlas_selftest.py` · HJ-1 | ÖZ-TEST |
| `review_panel.py` | HJ-03 | tani-kodu | `atlas_selftest.py` · HJ-1 | ÖZ-TEST |
| `review_panel.py` | HJ-04 | tani-kodu | `atlas_selftest.py` · HJ-1 | ÖZ-TEST |
| `review_panel.py` | HJ-05 | tani-kodu | `atlas_selftest.py` · HJ-1 | ÖZ-TEST |
| `review_panel.py` | HJ-06 | tani-kodu | `atlas_selftest.py` · HJ-1 | ÖZ-TEST |
| `review_panel.py` | HJ-07 | tani-kodu | `atlas_selftest.py` · HJ-1 | ÖZ-TEST |
| `review_panel.py` | HJ-08 | tani-kodu | — | YALNIZ TANI |
| `scope_profile_check.py` | SC-001 | veri-kimligi | `atlas_selftest.py` · yalnız fikstür (temel kapsam fiksturu) | TEST YOK |
| `scope_profile_check.py` | SC-002 | veri-kimligi | `atlas_selftest.py` · SRC-01/SRC-02 | ÖZ-TEST |
| `scope_profile_check.py` | SC-003 | veri-kimligi | `mutasyon_bataryasi.py` · yalnız fikstür (REC-01/SP-02 fiksturu) | TEST YOK |
| `scope_profile_check.py` | SC-004 | veri-kimligi | — | TEST YOK |
| `scope_profile_check.py` | SC-005 | veri-kimligi | `atlas_selftest.py` · PC-3 | ÖZ-TEST |
| `scope_profile_check.py` | SC-006 | veri-kimligi | `atlas_selftest.py` · PC-4 | ÖZ-TEST |
| `scope_profile_check.py` | SC-007 | veri-kimligi | `atlas_selftest.py` · SP-2 | ÖZ-TEST |
| `scope_profile_check.py` | SC-008 | veri-kimligi | `atlas_selftest.py` · yalnız fikstür (VD bolum capasi) | TEST YOK |
| `scope_profile_check.py` | SC-009 | veri-kimligi | `atlas_selftest.py` · yalnız fikstür (SP profil fiksturu) | TEST YOK |
| `scope_profile_check.py` | SC-010 | veri-kimligi | `atlas_selftest.py` · yalnız fikstür (SP profil fiksturu) | TEST YOK |
| `scope_profile_check.py` | SC-011 | veri-kimligi | — | TEST YOK |
| `scope_profile_check.py` | SC-012 | veri-kimligi | — | TEST YOK |
| `scope_profile_check.py` | SC-013 | veri-kimligi | — | TEST YOK |
| `scope_profile_check.py` | SC-014 | veri-kimligi | — | TEST YOK |
| `scope_profile_check.py` | SC-015 | veri-kimligi | — | TEST YOK |
| `scope_profile_check.py` | SC-016 | veri-kimligi | — | TEST YOK |
| `scope_profile_check.py` | SC-017 | veri-kimligi | — | TEST YOK |
| `scope_profile_check.py` | SC-018 | veri-kimligi | — | TEST YOK |
| `scope_profile_check.py` | SC-019 | veri-kimligi | — | TEST YOK |
| `scope_profile_check.py` | SC-020 | veri-kimligi | — | TEST YOK |
| `scope_profile_check.py` | SC-021 | veri-kimligi | — | TEST YOK |
| `scope_profile_check.py` | SC-022 | veri-kimligi | `temiz_teslim_selftest.py` · eksik-kapsam | ÖZ-TEST |
| `scope_profile_check.py` | SC-030 | veri-kimligi | `atlas_selftest.py` · yalnız fikstür (temel kapsam fiksturu) | TEST YOK |
| `chg_reconcile.py` | RECK-00 | tani-kodu | — | YALNIZ TANI |

Toplam: **41** kod-ici kimlik · **19** öz-test · **4** yalnız tanı · **18** test yok (bunlardan **6** yalnız fikstür, **12** hiç test referansı yok).


## Kapsam disi gerekcelerin calistirilabilir kaniti

Asagidaki her gerekce kendi kanit komutunu tasir. `make kapsam`
bu komutlarin tamamini kosar; biri basarisiz olursa kapi kirmizi
olur. Istisna satirlarinda komut gercek bir test kosusudur ve ham
cikti satiri beklenir; diger satirlarda komut kaynak/sinif/kanit
kaydini yeniden olcer. Bu bolumdeki **60** kaydin **22** tanesi butceyi olusturan test kaniti olmayan kod-ici kimliklerdir; **2** tanesi gercek test kosusudur (SEC-06/07), kalani yapisal kaynak/sinif kanitidir.

| Kategori | Kayit | Calistirilabilir kanit | Beklenen ham satir |
|---|---|---|---|
| istisna | `secret_scan.py` · SEC-06 | `python3 tools/sir_gecmis_selftest.py` | `PASS  eski commit kisisel e-postasi yakalanir` |
| istisna | `secret_scan.py` · SEC-07 | `python3 tools/sir_gecmis_selftest.py` | `PASS  sig klon fail-closed` |
| olu | `oztest_attest.py` · OZT-04 | `python3 tools/kapsam.py --kanit olu ATLAS_SABLONLAR/scripts/oztest_attest.py OZT-04` | `KANIT OK OLU OZT-04 · kodda basilmiyor` |
| olu | `api_surface.py` · API-03 | `python3 tools/kapsam.py --kanit olu KOD_SABLONLAR/scripts/api_surface.py API-03` | `KANIT OK OLU API-03 · kodda basilmiyor` |
| olu | `dep_audit.py` · DEP-02 | `python3 tools/kapsam.py --kanit olu KOD_SABLONLAR/scripts/dep_audit.py DEP-02` | `KANIT OK OLU DEP-02 · kodda basilmiyor` |
| referans | `verify_doi.py` · DEC-027 | `python3 tools/kapsam.py --kanit referans ATLAS_SABLONLAR/scripts/verify_doi.py DEC-027` | `KANIT OK REFERANS DEC-027 · bulgu etiketi degil` |
| kimliksiz | `ai_disclosure.py` | `python3 tools/kapsam.py --kanit kimliksiz ATLAS_SABLONLAR/scripts/ai_disclosure.py` | `KANIT OK KIMLIKSIZ ai_disclosure.py · tani` |
| kimliksiz | `apply_routing.py` | `python3 tools/kapsam.py --kanit kimliksiz ATLAS_SABLONLAR/scripts/apply_routing.py` | `KANIT OK KIMLIKSIZ apply_routing.py · kutuphane` |
| kimliksiz | `atlas_profil.py` | `python3 tools/kapsam.py --kanit kimliksiz ATLAS_SABLONLAR/scripts/atlas_profil.py` | `KANIT OK KIMLIKSIZ atlas_profil.py · kutuphane` |
| kimliksiz | `budget_guard.py` | `python3 tools/kapsam.py --kanit kimliksiz ATLAS_SABLONLAR/scripts/budget_guard.py` | `KANIT OK KIMLIKSIZ budget_guard.py · kapsam-disi` |
| kimliksiz | `gate_2c.py` | `python3 tools/kapsam.py --kanit kimliksiz ATLAS_SABLONLAR/scripts/gate_2c.py` | `KANIT OK KIMLIKSIZ gate_2c.py · kapsam-disi` |
| kimliksiz | `gate_merge.py` | `python3 tools/kapsam.py --kanit kimliksiz ATLAS_SABLONLAR/scripts/gate_merge.py` | `KANIT OK KIMLIKSIZ gate_merge.py · kapsam-disi` |
| kimliksiz | `review_panel.py` | `python3 tools/kapsam.py --kanit kimliksiz ATLAS_SABLONLAR/scripts/review_panel.py` | `KANIT OK KIMLIKSIZ review_panel.py · kapsam-disi` |
| kimliksiz | `verify_doi.py` | `python3 tools/kapsam.py --kanit kimliksiz ATLAS_SABLONLAR/scripts/verify_doi.py` | `KANIT OK KIMLIKSIZ verify_doi.py · tani` |
| kimliksiz | `apply_routing.py` | `python3 tools/kapsam.py --kanit kimliksiz KOD_SABLONLAR/scripts/apply_routing.py` | `KANIT OK KIMLIKSIZ apply_routing.py · kutuphane` |
| kimliksiz | `budget_guard.py` | `python3 tools/kapsam.py --kanit kimliksiz KOD_SABLONLAR/scripts/budget_guard.py` | `KANIT OK KIMLIKSIZ budget_guard.py · kapsam-disi` |
| kimliksiz | `imzala.py` | `python3 tools/kapsam.py --kanit kimliksiz KOD_SABLONLAR/scripts/imzala.py` | `KANIT OK KIMLIKSIZ imzala.py · kutuphane` |
| kimliksiz | `katalog_kontrol.py` | `python3 tools/kapsam.py --kanit kimliksiz KOD_SABLONLAR/scripts/katalog_kontrol.py` | `KANIT OK KIMLIKSIZ katalog_kontrol.py · kapsam-disi` |
| kimliksiz | `kod_gate_merge.py` | `python3 tools/kapsam.py --kanit kimliksiz KOD_SABLONLAR/scripts/kod_gate_merge.py` | `KANIT OK KIMLIKSIZ kod_gate_merge.py · kapsam-disi` |
| kod-ici | `ai_disclosure.py` · AI-00 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/ai_disclosure.py AI-00` | `KANIT OK KOD-ICI AI-00 · tani-kodu · tur=oz-test` |
| kod-ici | `ai_disclosure.py` · AI-01 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/ai_disclosure.py AI-01` | `KANIT OK KOD-ICI AI-01 · tani-kodu · tur=oz-test` |
| kod-ici | `ai_disclosure.py` · AI-02 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/ai_disclosure.py AI-02` | `KANIT OK KOD-ICI AI-02 · tani-kodu · tur=oz-test` |
| kod-ici | `ai_disclosure.py` · AI-03 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/ai_disclosure.py AI-03` | `KANIT OK KOD-ICI AI-03 · tani-kodu · tur=yok` |
| kod-ici | `ai_disclosure.py` · AI-04 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/ai_disclosure.py AI-04` | `KANIT OK KOD-ICI AI-04 · tani-kodu · tur=oz-test` |
| kod-ici | `olgu_lint.py` · OLGU-01 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/olgu_lint.py OLGU-01` | `KANIT OK KOD-ICI OLGU-01 · tani-kodu · tur=oz-test` |
| kod-ici | `olgu_lint.py` · OLGU-02 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/olgu_lint.py OLGU-02` | `KANIT OK KOD-ICI OLGU-02 · tani-kodu · tur=yok` |
| kod-ici | `olgu_lint.py` · OLGU-03 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/olgu_lint.py OLGU-03` | `KANIT OK KOD-ICI OLGU-03 · tani-kodu · tur=oz-test` |
| kod-ici | `review_panel.py` · HJ-00 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/review_panel.py HJ-00` | `KANIT OK KOD-ICI HJ-00 · tani-kodu · tur=oz-test` |
| kod-ici | `review_panel.py` · HJ-01 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/review_panel.py HJ-01` | `KANIT OK KOD-ICI HJ-01 · tani-kodu · tur=oz-test` |
| kod-ici | `review_panel.py` · HJ-02 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/review_panel.py HJ-02` | `KANIT OK KOD-ICI HJ-02 · tani-kodu · tur=oz-test` |
| kod-ici | `review_panel.py` · HJ-03 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/review_panel.py HJ-03` | `KANIT OK KOD-ICI HJ-03 · tani-kodu · tur=oz-test` |
| kod-ici | `review_panel.py` · HJ-04 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/review_panel.py HJ-04` | `KANIT OK KOD-ICI HJ-04 · tani-kodu · tur=oz-test` |
| kod-ici | `review_panel.py` · HJ-05 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/review_panel.py HJ-05` | `KANIT OK KOD-ICI HJ-05 · tani-kodu · tur=oz-test` |
| kod-ici | `review_panel.py` · HJ-06 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/review_panel.py HJ-06` | `KANIT OK KOD-ICI HJ-06 · tani-kodu · tur=oz-test` |
| kod-ici | `review_panel.py` · HJ-07 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/review_panel.py HJ-07` | `KANIT OK KOD-ICI HJ-07 · tani-kodu · tur=oz-test` |
| kod-ici | `review_panel.py` · HJ-08 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/review_panel.py HJ-08` | `KANIT OK KOD-ICI HJ-08 · tani-kodu · tur=yok` |
| kod-ici | `scope_profile_check.py` · SC-001 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-001` | `KANIT OK KOD-ICI SC-001 · veri-kimligi · tur=fikstur` |
| kod-ici | `scope_profile_check.py` · SC-002 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-002` | `KANIT OK KOD-ICI SC-002 · veri-kimligi · tur=oz-test` |
| kod-ici | `scope_profile_check.py` · SC-003 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-003` | `KANIT OK KOD-ICI SC-003 · veri-kimligi · tur=fikstur` |
| kod-ici | `scope_profile_check.py` · SC-004 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-004` | `KANIT OK KOD-ICI SC-004 · veri-kimligi · tur=yok` |
| kod-ici | `scope_profile_check.py` · SC-005 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-005` | `KANIT OK KOD-ICI SC-005 · veri-kimligi · tur=oz-test` |
| kod-ici | `scope_profile_check.py` · SC-006 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-006` | `KANIT OK KOD-ICI SC-006 · veri-kimligi · tur=oz-test` |
| kod-ici | `scope_profile_check.py` · SC-007 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-007` | `KANIT OK KOD-ICI SC-007 · veri-kimligi · tur=oz-test` |
| kod-ici | `scope_profile_check.py` · SC-008 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-008` | `KANIT OK KOD-ICI SC-008 · veri-kimligi · tur=fikstur` |
| kod-ici | `scope_profile_check.py` · SC-009 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-009` | `KANIT OK KOD-ICI SC-009 · veri-kimligi · tur=fikstur` |
| kod-ici | `scope_profile_check.py` · SC-010 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-010` | `KANIT OK KOD-ICI SC-010 · veri-kimligi · tur=fikstur` |
| kod-ici | `scope_profile_check.py` · SC-011 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-011` | `KANIT OK KOD-ICI SC-011 · veri-kimligi · tur=yok` |
| kod-ici | `scope_profile_check.py` · SC-012 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-012` | `KANIT OK KOD-ICI SC-012 · veri-kimligi · tur=yok` |
| kod-ici | `scope_profile_check.py` · SC-013 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-013` | `KANIT OK KOD-ICI SC-013 · veri-kimligi · tur=yok` |
| kod-ici | `scope_profile_check.py` · SC-014 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-014` | `KANIT OK KOD-ICI SC-014 · veri-kimligi · tur=yok` |
| kod-ici | `scope_profile_check.py` · SC-015 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-015` | `KANIT OK KOD-ICI SC-015 · veri-kimligi · tur=yok` |
| kod-ici | `scope_profile_check.py` · SC-016 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-016` | `KANIT OK KOD-ICI SC-016 · veri-kimligi · tur=yok` |
| kod-ici | `scope_profile_check.py` · SC-017 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-017` | `KANIT OK KOD-ICI SC-017 · veri-kimligi · tur=yok` |
| kod-ici | `scope_profile_check.py` · SC-018 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-018` | `KANIT OK KOD-ICI SC-018 · veri-kimligi · tur=yok` |
| kod-ici | `scope_profile_check.py` · SC-019 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-019` | `KANIT OK KOD-ICI SC-019 · veri-kimligi · tur=yok` |
| kod-ici | `scope_profile_check.py` · SC-020 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-020` | `KANIT OK KOD-ICI SC-020 · veri-kimligi · tur=yok` |
| kod-ici | `scope_profile_check.py` · SC-021 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-021` | `KANIT OK KOD-ICI SC-021 · veri-kimligi · tur=yok` |
| kod-ici | `scope_profile_check.py` · SC-022 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-022` | `KANIT OK KOD-ICI SC-022 · veri-kimligi · tur=oz-test` |
| kod-ici | `scope_profile_check.py` · SC-030 | `python3 tools/kapsam.py --kanit kod-ici ATLAS_SABLONLAR/scripts/scope_profile_check.py SC-030` | `KANIT OK KOD-ICI SC-030 · veri-kimligi · tur=fikstur` |
| kod-ici | `chg_reconcile.py` · RECK-00 | `python3 tools/kapsam.py --kanit kod-ici KOD_SABLONLAR/scripts/chg_reconcile.py RECK-00` | `KANIT OK KOD-ICI RECK-00 · tani-kodu · tur=yok` |

Butce satirlarinda kanit, kimligin neden kural olmadigini ve
neden test kaniti sayilmadigini olcer; test eklendiginde
`KOD_ICI_TEST_KANITI` kaydi guncellenir ve butce tabani duser.


Not: `verify_doi.py` tarandi; bildirilen kural kimligi yok.
Dosyadaki `DEC-027` bir karar referansidir, kural degil; bu
yuzden `ag` sinifi envanterde kural olarak temsil edilmiyor.


## Tarama kaniti

`Baslikta` satir basindaki kural bildirimleridir. `Bolum basligi`
dosyanin herhangi bir yerindeki `# --- KIMLIK` basliklaridir; ilk 100
satir siniri YOKTUR. `Yeni`, yalniz bolum basliginda gorunen ve ust
listeye yazilmamis kimliklerdir. Envanter, iki kumenin birlesimidir.
Tarama `read_text().splitlines()` uzerinden tum dosyayi gezer;
`FRZ-08` 114. satirda bildirildigi halde envanterdedir. Bu, ilk 100
satir sinirinin olmadiginin canli kanitidir.

`DEC-10/12` ve `GM-17/18` gibi degisiklik etiketleri kural kimligi
degildir; yalnizca kural bildirimleri ve `# --- KIMLIK` basliklari
envantere alinir. `CHK-00` gibi ara kodlar ile kod icinde string
literal olarak uretilen AI/HJ/OLGU/SC/RECK kimlikleri yukaridaki
`Kod icinde uretilen kimlikler` tablosunda gerekcesiyle ayri tutulur;
sessizce yok sayilmaz.

| Betik | Baslikta | Bolum basligi | Yeni | Envanter |
|---|---|---|---|---|
| `ai_disclosure.py` | 0 | 0 | 0 | 0 |
| `apply_routing.py` | 0 | 0 | 0 | 0 |
| `atlas_profil.py` | 0 | 0 | 0 | 0 |
| `budget_guard.py` | 0 | 0 | 0 | 0 |
| `check_models.py` | 8 | 0 | 0 | 8 |
| `cite_match.py` | 3 | 3 | 0 | 3 |
| `declaration_check.py` | 7 | 0 | 0 | 7 |
| `fix_reconcile.py` | 6 | 6 | 0 | 6 |
| `gate_2c.py` | 0 | 0 | 0 | 0 |
| `gate_merge.py` | 0 | 0 | 0 | 0 |
| `olgu_lint.py` | 3 | 0 | 0 | 3 |
| `oztest_attest.py` | 5 | 0 | 0 | 5 |
| `prompt_lint.py` | 12 | 0 | 0 | 12 |
| `provenance_check.py` | 0 | 3 | 3 | 3 |
| `quote_ratio.py` | 2 | 1 | 0 | 2 |
| `review_panel.py` | 0 | 0 | 0 | 0 |
| `scope_profile_check.py` | 7 | 5 | 0 | 7 |
| `source_class_check.py` | 3 | 0 | 0 | 3 |
| `teslim_imza.py` | 6 | 0 | 0 | 6 |
| `translit_check.py` | 2 | 2 | 0 | 2 |
| `verify_doi.py` | 0 | 0 | 0 | 0 |
| `api_surface.py` | 4 | 0 | 0 | 4 |
| `apply_routing.py` | 0 | 0 | 0 | 0 |
| `budget_guard.py` | 0 | 0 | 0 | 0 |
| `chg_reconcile.py` | 9 | 0 | 0 | 9 |
| `dep_audit.py` | 5 | 0 | 0 | 5 |
| `freeze_check.py` | 7 | 3 | 1 | 8 |
| `imzala.py` | 0 | 0 | 0 | 0 |
| `katalog_kontrol.py` | 0 | 0 | 0 | 0 |
| `kod_gate_merge.py` | 0 | 0 | 0 | 0 |
| `perm_lint.py` | 8 | 0 | 0 | 8 |
| `secret_scan.py` | 7 | 0 | 0 | 7 |
| `test_attest.py` | 12 | 1 | 0 | 12 |

Toplam: 33 betik · 120 tekil kural; her satirda Envanter = Baslikta ∪ Bolum basligi.

## Referans olarak ayiklanan kimlikler

Asagidaki kimlikler bir betigin urettigi kural degil, baska bir
kurala/karara yapilan atiftir; envantere sayilmaz.

| Betik | Ayiklanan kimlik | Gerekce |
|---|---|---|
| `verify_doi.py` | DEC-027 | DEC karar kimligi; verify_doi bu kurali uygulamaz, DEC-027 bolum-farkindaligi politikasina atif yapar |

## REC ailesi vakalari

Her satir `make mutasyon` ile kosulur: temiz taban rc=0 ve FAIL izi
yok; tek ihlal yalniz hedef kuralin FAIL etiketiyle rc=1; ihlal geri
alininca kontrol kosusu rc=0. Alternatif satirlar ayni kuralin ikinci
tip ihlalidir; kopya degil, farkli hata dalidir.

| Vaka | Hedef kural | Aciklama |
|---|---|---|
| REC-01 | REC-01 | FAZ1 bulgu == FAZ2 FIX |
| REC-02 | REC-02 | oncelik dagilimi ayni |
| REC-02-CIFT-ONCELIK | REC-02 | ayni FIX-ID iki farkli oncelikle |
| REC-03 | REC-03 | FAZ1 bulgusu FAZ2 de atifli |
| REC-04 | REC-04 | UYGULANMIS FIX MASTER da gorunur |
| REC-05 | REC-05 | gate 2B KANITLI iddiasi dogrulanir |
| REC-05-BOZUK-JSON | REC-05 | gate 2B JSON bozuk |
| REC-05-REKONSILIASYON-BOZUK | REC-05 | manifest_reconciliation liste degil |
| REC-06 | REC-06 | hayalet kanit yok |
| REC-06-COKLU-HAYALET | REC-06 | birden fazla hayalet FIX-ID |

## Tam envanter

| Betik | Kural | Mutasyon vakasi | Durum | Gerekce |
|---|---|---|---|---|
| `check_models.py` | MOD-01 | MOD-01 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: MOD-01 |
| `check_models.py` | MOD-02 | MOD-02 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: MOD-02 |
| `check_models.py` | MOD-03 | MOD-03 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: MOD-03 |
| `check_models.py` | MOD-04 | MOD-04 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: MOD-04 |
| `check_models.py` | MOD-05 | MOD-05, MOD-05-TOOLCALL | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: MOD-05, MOD-05-TOOLCALL |
| `check_models.py` | MOD-06 | MOD-06 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: MOD-06 |
| `check_models.py` | MOD-07 | MOD-07 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: MOD-07 |
| `check_models.py` | MOD-08 | MOD-08, MOD-08-KOK-DISI, MOD-08-DOSYA-DEGIL | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: MOD-08, MOD-08-KOK-DISI, MOD-08-DOSYA-DEGIL |
| `cite_match.py` | CITE-01 | CITE-01 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: CITE-01 |
| `cite_match.py` | CITE-02 | CITE-02 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: CITE-02 |
| `cite_match.py` | CITE-03 | CITE-03 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: CITE-03 |
| `declaration_check.py` | DEC-01 | DEC-01 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: DEC-01 |
| `declaration_check.py` | DEC-02 | DEC-02 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: DEC-02 |
| `declaration_check.py` | DEC-03 | ATLAS-DEC-03 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: ATLAS-DEC-03 |
| `declaration_check.py` | DEC-04 | DEC-04 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: DEC-04 |
| `declaration_check.py` | DEC-05 | DEC-05 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: DEC-05 |
| `declaration_check.py` | DEC-06 | DEC-06 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: DEC-06 |
| `declaration_check.py` | DEC-07 | DEC-07 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: DEC-07 |
| `fix_reconcile.py` | REC-01 | REC-01 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: REC-01 |
| `fix_reconcile.py` | REC-02 | REC-02, REC-02-CIFT-ONCELIK | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: REC-02, REC-02-CIFT-ONCELIK |
| `fix_reconcile.py` | REC-03 | REC-03 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: REC-03 |
| `fix_reconcile.py` | REC-04 | REC-04 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: REC-04 |
| `fix_reconcile.py` | REC-05 | REC-05, REC-05-BOZUK-JSON, REC-05-REKONSILIASYON-BOZUK | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: REC-05, REC-05-BOZUK-JSON, REC-05-REKONSILIASYON-BOZUK |
| `fix_reconcile.py` | REC-06 | REC-06, REC-06-COKLU-HAYALET | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: REC-06, REC-06-COKLU-HAYALET |
| `olgu_lint.py` | OLGU-04 | OLGU-04 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: OLGU-04 |
| `olgu_lint.py` | OLGU-05 | OLGU-05 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: OLGU-05 |
| `olgu_lint.py` | OLGU-06 | OLGU-06 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: OLGU-06 |
| `oztest_attest.py` | OZT-01 | OZT-01 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: OZT-01 |
| `oztest_attest.py` | OZT-02 | OZT-02 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: OZT-02 |
| `oztest_attest.py` | OZT-03 | OZT-03 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: OZT-03 |
| `oztest_attest.py` | OZT-05 | OZT-05 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: OZT-05 |
| `oztest_attest.py` | OZT-06 | OZT-06 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: OZT-06 |
| `prompt_lint.py` | PL-01 | PL-01 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: PL-01 |
| `prompt_lint.py` | PL-02 | PL-02 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: PL-02 |
| `prompt_lint.py` | PL-04 | PL-04 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: PL-04 |
| `prompt_lint.py` | PL-09 | PL-09 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: PL-09 |
| `prompt_lint.py` | PL-10 | ATLAS-PL-10 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: ATLAS-PL-10 |
| `prompt_lint.py` | PL-11 | PL-11 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: PL-11 |
| `prompt_lint.py` | PL-12 | PL-12 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: PL-12 |
| `prompt_lint.py` | PL-13 | PL-13 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: PL-13 |
| `prompt_lint.py` | PL-14 | PL-14 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: PL-14 |
| `prompt_lint.py` | PL-16 | PL-16 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: PL-16 |
| `prompt_lint.py` | PL-18 | PL-18 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: PL-18 |
| `prompt_lint.py` | PL-19 | PL-19, PL-19-UYARI, PL-19-JSON-YOK | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: PL-19, PL-19-UYARI, PL-19-JSON-YOK |
| `provenance_check.py` | CHK-01 | CHK-01 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: CHK-01 |
| `provenance_check.py` | CHK-02 | CHK-02 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: CHK-02 |
| `provenance_check.py` | CHK-05 | CHK-05 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: CHK-05 |
| `quote_ratio.py` | QR-01 | QR-01 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: QR-01 |
| `quote_ratio.py` | QR-02 | ATLAS-QR-02, QR-02-DENGE | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: ATLAS-QR-02, QR-02-DENGE |
| `scope_profile_check.py` | SP-01 | SP-01 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: SP-01 |
| `scope_profile_check.py` | SP-02 | SP-02 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: SP-02 |
| `scope_profile_check.py` | SP-03 | SP-03 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: SP-03 |
| `scope_profile_check.py` | SP-04 | SP-04 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: SP-04 |
| `scope_profile_check.py` | SP-05 | SP-05 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: SP-05 |
| `scope_profile_check.py` | SP-06 | SP-06 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: SP-06 |
| `scope_profile_check.py` | SP-07 | SP-07 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: SP-07 |
| `source_class_check.py` | SRC-01 | SRC-01 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: SRC-01 |
| `source_class_check.py` | SRC-02 | SRC-02 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: SRC-02 |
| `source_class_check.py` | SRC-03 | SRC-03 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: SRC-03 |
| `teslim_imza.py` | TSL-01 | TSL-01 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TSL-01 |
| `teslim_imza.py` | TSL-02 | TSL-02 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TSL-02 |
| `teslim_imza.py` | TSL-03 | TSL-03 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TSL-03 |
| `teslim_imza.py` | TSL-04 | TSL-04 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TSL-04 |
| `teslim_imza.py` | TSL-05 | TSL-05, TSL-05-ANAHTAR | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: TSL-05, TSL-05-ANAHTAR |
| `teslim_imza.py` | TSL-06 | TSL-06 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TSL-06 |
| `translit_check.py` | TR-01 | TR-01 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TR-01 |
| `translit_check.py` | TR-02 | TR-02 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TR-02 |
| `api_surface.py` | API-01 | API-01 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: API-01 |
| `api_surface.py` | API-02 | API-02 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: API-02 |
| `api_surface.py` | API-04 | API-04 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: API-04 |
| `api_surface.py` | API-05 | API-05 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: API-05 |
| `chg_reconcile.py` | RECK-01 | RECK-01 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: RECK-01 |
| `chg_reconcile.py` | RECK-02 | RECK-02 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: RECK-02 |
| `chg_reconcile.py` | RECK-03 | RECK-03 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: RECK-03 |
| `chg_reconcile.py` | RECK-04 | RECK-04 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: RECK-04 |
| `chg_reconcile.py` | RECK-05 | RECK-05 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: RECK-05 |
| `chg_reconcile.py` | RECK-06 | RECK-06 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: RECK-06 |
| `chg_reconcile.py` | RECK-07 | RECK-07 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: RECK-07 |
| `chg_reconcile.py` | RECK-08 | RECK-08 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: RECK-08 |
| `chg_reconcile.py` | RECK-09 | RECK-09 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: RECK-09 |
| `dep_audit.py` | DEP-01 | DEP-01 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: DEP-01 |
| `dep_audit.py` | DEP-03 | DEP-03 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: DEP-03 |
| `dep_audit.py` | DEP-04 | DEP-04 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: DEP-04 |
| `dep_audit.py` | DEP-05 | DEP-05 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: DEP-05 |
| `dep_audit.py` | DEP-06 | DEP-06 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: DEP-06 |
| `freeze_check.py` | FRZ-01 | FRZ-01, FRZ-01-KAYIP, FRZ-01-02 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: FRZ-01, FRZ-01-KAYIP, FRZ-01-02 |
| `freeze_check.py` | FRZ-02 | FRZ-01-02, FRZ-02, FRZ-02-KAYIP | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: FRZ-01-02, FRZ-02, FRZ-02-KAYIP |
| `freeze_check.py` | FRZ-03 | FRZ-03 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: FRZ-03 |
| `freeze_check.py` | FRZ-04 | FRZ-04 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: FRZ-04 |
| `freeze_check.py` | FRZ-05 | FRZ-05 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: FRZ-05 |
| `freeze_check.py` | FRZ-06 | FRZ-06 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: FRZ-06 |
| `freeze_check.py` | FRZ-07 | FRZ-07 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: FRZ-07 |
| `freeze_check.py` | FRZ-08 | FRZ-08, FRZ-08-IMZA, FRZ-08-GECERSIZ-IMZA, FRZ-08-P1, FRZ-08-IMZASIZ | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: FRZ-08, FRZ-08-IMZA, FRZ-08-GECERSIZ-IMZA, FRZ-08-P1, FRZ-08-IMZASIZ |
| `perm_lint.py` | PERM-01 | KOD-PERM-01 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: KOD-PERM-01 |
| `perm_lint.py` | PERM-02 | PERM-02 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: PERM-02 |
| `perm_lint.py` | PERM-03 | PERM-03 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: PERM-03 |
| `perm_lint.py` | PERM-04 | PERM-04 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: PERM-04 |
| `perm_lint.py` | PERM-05 | PERM-05 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: PERM-05 |
| `perm_lint.py` | PERM-06 | PERM-06 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: PERM-06 |
| `perm_lint.py` | PERM-07 | PERM-07 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: PERM-07 |
| `perm_lint.py` | PERM-08 | PERM-08 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: PERM-08 |
| `secret_scan.py` | SEC-01 | SEC-01 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: SEC-01 |
| `secret_scan.py` | SEC-02 | KOD-SEC-02 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: KOD-SEC-02 |
| `secret_scan.py` | SEC-03 | SEC-03 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: SEC-03 |
| `secret_scan.py` | SEC-04 | SEC-04 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: SEC-04 |
| `secret_scan.py` | SEC-05 | SEC-05 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: SEC-05 |
| `secret_scan.py` | SEC-06 | — | KAPSAM DISI | istisna: Olculdu: tools/sir_gecmis_selftest.py vaka_bolunmus_eposta + vaka_eski_kisisel_eposta ile PII kuralini uctan uca atesler; mutasyon bataryasinin kopyasi .git tasimadigi icin ayni Git senaryosu orada kurulmuyor. Gelecekte ayni fixture bataryaya tasinirsa bu istisna kaldirilmalidir. Kanit: python3 tools/sir_gecmis_selftest.py | PASS  eski commit kisisel e-postasi yakalanir |
| `secret_scan.py` | SEC-07 | — | KAPSAM DISI | istisna: Olculdu: tools/sir_gecmis_selftest.py vaka_shallow + vaka_git_yok ile eksik/bozuk Git gecmisini fail-closed atesler; batarya kopyasi .git tasimadigi icin bu senaryo dogrudan bataryada kurulamiyor. Gercek kapi make dogrula on kosulu olarak kosar. Kanit: python3 tools/sir_gecmis_selftest.py | PASS  sig klon fail-closed |
| `test_attest.py` | TST-01 | TST-01 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TST-01 |
| `test_attest.py` | TST-02 | TST-02 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TST-02 |
| `test_attest.py` | TST-03 | TST-03 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TST-03 |
| `test_attest.py` | TST-04 | TST-04 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TST-04 |
| `test_attest.py` | TST-05 | TST-05 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TST-05 |
| `test_attest.py` | TST-06 | TST-06 | BEKLENEN BULGU·KANITSIZ | vaka var, son kosu kaniti YOK: TST-06 |
| `test_attest.py` | TST-07 | TST-07 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TST-07 |
| `test_attest.py` | TST-08 | TST-08 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TST-08 |
| `test_attest.py` | TST-09 | TST-09 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TST-09 |
| `test_attest.py` | TST-10 | TST-10 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TST-10 |
| `test_attest.py` | TST-11 | TST-11 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TST-11 |
| `test_attest.py` | TST-12 | TST-12 | TEST EDILDI·KANITSIZ | vaka var, son kosu kaniti YOK: TST-12 |
