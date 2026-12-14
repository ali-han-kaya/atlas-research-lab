# Yayın sözleşmesi — iki ağaç

Bu belge, özel laboratuvar ağacı (kaynak) ile public depo (hedef) arasındaki
yayın sözleşmesini tanımlar. Public depo mekanizmadır; makale, korpus, ham veri
ve kişisel oturum kaydı public depoya girmez. İçerik sınırı
[`YAYIN-SOZLESMESI.md`](YAYIN-SOZLESMESI.md) ve
[`../tools/yayin_manifest.json`](../tools/yayin_manifest.json) ile aynıdır.

## 1. İki ağaç ve tek yön

| Ağaç | Rol |
|---|---|
| Özel laboratuvar (`ATLAS_LAB`) | Mekanizmanın üretildiği ve güncellendiği yer |
| Public depo (`KOK`) | Yayımlanan mekanizma kopyası |

Aktarım tek yönlüdür. `tools/yayinla.py` kaynak ağaçtaki açık listeyi public
ağaca taşır; public ağaçtan özel ağaca geri yazım yoktur. Geri taşıma
[`YAYIN-SOZLESMESI.md`](YAYIN-SOZLESMESI.md) içindeki backport kurallarına
tabidir.

```bash
python3 tools/yayinla.py --lab <kaynak-lab-koku>            # kuru koşu
python3 tools/yayinla.py --lab <kaynak-lab-koku> --uygula   # planı yaz
make yayinla ATLAS_LAB=<kaynak-lab-koku>
make yayinla ATLAS_LAB=<kaynak-lab-koku> UYGULA=1
```

`yayinla` yalnız `KOKLER`, `DOSYALAR`, `TOOLKIT_DOSYALARI`, `TOOLKIT_KOKLER`
ve `DOCS_DOSYALARI` listelerindeki yolları taşır. `--uygula` commit, push veya
tag oluşturmaz.

## 2. 216 dosyalık plan

Yayın yüzeyi **216 dosyadır**. Plan 219 yoldur; iki defter ve yeni DEVIR
planda kalır, 216'nın dışındadır:

| Defter | Yol | Ayrı kapı |
|---|---|---|
| DERSLER | `docs/DERSLER_v1_2026-08-30.md` | `OLGU-06` |
| OLGULAR | `docs/OLGULAR.md` | `OLG-1`, `OLGU-03`, `OLGU-04` |
| DEVIR | `docs/DEVIR-2026-11-22-1923.md` | `OLGU-06` |

- `planda = 219`, `dosya_sayisi = 216`, `216 + 3 = 219`.
- 216'nın 193'ü normal dosya, 23'ü `.opencode/agent` symlink'idir. Symlink'in
  SHA-256 değeri hedef metninin SHA-256 değeridir; kayıtta `tur: "link"` yazar.
- Üç yol `ATLANDI` listesindedir: `ATLAS_SABLONLAR/scripts/OZTEST-TABAN.json`,
  `ATLAS_SABLONLAR/scripts/atlas_selftest.py`, `docs/OLGULAR.md`. Yerel
  baseline'da `YAYIN-1` testi yoktur; public 146, yerel 145 test koşar.
  `ATLANDI` yolları aktarılmaz, plan sayısında kalır.

Tek kayıt [`YAYIN-MANIFESTI.json`](YAYIN-MANIFESTI.json) dosyasıdır:

| Alan | Anlam |
|---|---|
| `surum` | `YAYIN-MANIFESTI/v1` |
| `kaynak_head` | Kaynak ağacın Git HEAD'i (40 hex) |
| `kaynak_profil` | `yerel` |
| `kamu_head` | Manifestin dayandığı public commit; HEAD'in atası olmalı |
| `planda` / `dosya_sayisi` | 219 / 216 |
| `haric` | Üç hariç yolu (iki defter + yeni DEVIR) |
| `dosyalar` | 216 × `{yol, sha256}`; symlink'te `tur: "link"` |
| `parite` | `planda=219`, `yeni=0`, `degisen=0`, `silinen=0`, `ayni=219`, 3 `atlandi` |
| `sir_taramasi` | `TEMIZ`, `bulgu=0`, `kapsam=219`, `duzenli=196`, `link=23` |

Manifest plan dışıdır: `yayinla` onu kopyalamaz, `KORUNAN` silmesini engeller.
Public CI manifesti şu komutla doğrular:

```bash
make yayin-manifesti-dogrula
```

Doğrulayıcı 216 hash'ini mevcut dosyalarla, 216'yı `yayinla.topla(KOK) −
üç hariç dosya` kümesiyle ve her `(yol, sha256)` çiftini
`attestation.json` `files` listesiyle karşılaştırır. Yabancı bir yol veya
değişmiş bir hash FAIL verir.

## 3. Public-only katman

Public deponun kendi katmanı `tools/yayinla.py` içindeki `KORUNAN` ve
`KORUNAN_KOKLER` listelerindedir. Aktarım bu yolları silmez ve üzerine
yazmaz. Katman plan 219'un parçası değildir.

Doğrulanmış gruplar:

| Grup | Örnek |
|---|---|
| Kök dosyalar | `README.md`, `Makefile`, `LICENSE`, `SECURITY.md`, `.gitignore` |
| Public-only belgeler | `docs/YAYIN-SOZLESMESI.md`, `docs/YAYIN-PLANI.md`, `docs/CALISTIRMA-MAKBUZU.md`, `docs/VAKA-CALISMASI.md`, `docs/BORC.md` |
| Manifest katmanı | `docs/YAYIN-MANIFESTI.json`, `tools/yayin_manifesti.py`, `tools/yayin_manifesti_dogrula.py`, `.github/workflows/yayin-manifesti.yml` |
| Katalog katmanı | `KOD_SABLONLAR/.github/workflows/katalog-kontrol.yml`, `KOD_SABLONLAR/scripts/katalog_kontrol.py` |
| Korunan kökler | `.github`, `tools` (`KORUNAN_KOKLER`) |

`KORUNAN` bazı **ayrılmış** yolları da taşır; örneğin
`docs/BACKPORT-SOZLESMESI.md` listede vardır ama dosya ağaçta yoktur.
`fazlalik` yalnız var olan yolları gördüğü için bu kayıt zararsızdır; canlı
belge sayılmaz.

`fazlalik` hedefte olup planda olmayan dosyaları `silinecek` sayar;
`KORUNAN` ve `KORUNAN_KOKLER` bu taramanın dışındadır.

### Yeni public-only dosya prosedürü

1. Yolu aynı değişiklikte iki yere yaz:
   `tools/yayin_manifest.json` içindeki `izinli` listesine ve
   `tools/yayinla.py` içindeki `KORUNAN` listesine.
2. `make yayin-kapisi` çalıştır. Bu kapı `izinli` listesini denetler; eksikse
   `YAYIN-01` verir.
3. `python3 tools/yayinla.py --lab <lab>` çalıştır. `KORUNAN` eksikse yeni
   dosya `SILINECEK` görünür ve parite 0/0/0 olmaz.
4. `make kamu-lint` ve `make dokuman-sozlesmesi` çalıştır.

Bu belge de public-only katmandadır. Bu değişiklik belgeyi ekledi ve
`izinli`/`KORUNAN` listelerini güncelledi. `yayin-kapisi` `YAYIN-01` vermez;
kuru koşu `silinecek=0` gösterir.

### `scripts/kur_hooks.sh` istisnası

`scripts/` kök dizini bilerek yayımlanmaz; oradaki batarya kişisel çalışma
sözleşmesine bağlıdır ve sahibin mutlak yolunu taşır. Açık listede iki dosya
vardır: `scripts/kur_hooks.sh` ve `scripts/yedek_al.sh`. Bunlardan yalnız
`kur_hooks.sh` ayrıca korunur; iki dosyanın rolleri şöyledir:

| Rol | Yer | Sonuç |
|---|---|---|
| Plan üyesi | `DOSYALAR` | `kur_hooks.sh` ve `yedek_al.sh` 219 planına girer, public ağaca taşınır |
| Korunan üye | `KORUNAN` | Yalnız `kur_hooks.sh`; aktarım silmez |

Dosya klon başına bir kez `git config core.hooksPath .githooks` çalıştırır ve
`.githooks/pre-commit` ile `.githooks/pre-push` dosyalarını çalıştırılabilir
yapar; sır kapısını kurar. `KALDIRILAN_KOKLER` içindeki `scripts/` açık
listede olmayan yolları hedefte bırakmaz.

## 4. Parity ölçümü

Parity, kaynak planının public hedefle birebir aynı olmasıdır. Ölçüm kuru
koşudur; hiçbir şey yazmaz:

```bash
python3 tools/yayinla.py --lab <kaynak-lab-koku>
```

Beklenen çıktı:

```text
  planda=219 · yeni=0 · degisen=0 · ayni=219 · silinecek=0
    ATLANDI   ATLAS_SABLONLAR/scripts/OZTEST-TABAN.json (yerel baseline: YAYIN-1 yok)
    ATLANDI   ATLAS_SABLONLAR/scripts/atlas_selftest.py (yerel baseline: YAYIN-1 yok)
    ATLANDI   docs/OLGULAR.md (yerel baseline: YAYIN-1 yok)

SIR TARAMASI: temiz (0 bulgu)

PARITE: TEMIZ — 0 yeni / 0 degisen / 0 silinen
```

Kurallar:

- `yeni`, `degisen` veya `silinecek` sıfırdan farklıysa `--uygula` körlemesine
  çalıştırılmaz. Önce kaynak ve public ağaç hizalanır.
- `silinecek` içinde bir public-only dosya varsa dosya silinmez; `KORUNAN` ve
  `izinli` listeleri düzeltilir.
- `DEGISEN docs/DERSLER_v1_2026-08-30.md` görünüyorsa iki ağacın DERSLER
  kopyası ayrışmıştır. `OZEL_DERSLER` işaretli son eki aktarım dışıdır;
  işaretsiz gövde iki ağaçta eşit olmalıdır.
- Sır taraması bulgu verirse hiçbir şey yazılmaz. Manifest üretimi de parity
  0/0/0 ve sır temiz olmadan manifest yazmaz.

Yazma sonrası doğrulama sırası:

```bash
make kamu-lint
python3 tools/kanit_dogrula.py
python3 ATLAS_SABLONLAR/scripts/olgu_lint.py
make yayin-manifesti-dogrula
make yayin-kapisi
make dokuman-sozlesmesi
python3 ATLAS_SABLONLAR/scripts/atlas_selftest.py --sessiz
```

Public `atlas_selftest` 146/146, yerel `atlas_selftest` 145/145 vermelidir.
Public CI `.github/workflows/yayin-manifesti.yml` içinde `make kamu-lint
yayin-manifesti-dogrula` ve `olgu_lint` koşar; workflow attestation'ı
doğrulayabilmek için `fetch-depth: 0` kullanır.

## 5. DERS ve OLGU-06 ayrımı

| Defter | İçerik | Kapı |
|---|---|---|
| `DERSLER` | Her mekanizma commit'i için ders satırı: tarih, ders, mekanizma, ölçüm, karar, commit hash'i | `OLGU-06` |
| `OLGULAR` | Sayısal olguların tek kaynak tablosu ve makine-okunur blok | `OLG-1`, `OLGU-03`, `OLGU-04` |

`OLGU-06`, son kanonik `DEVIR` dosyasından sonraki mekanizma commit'lerinin
`DERSLER` satırlarında bulunup Git commit'lerine çözüldüğünü denetler.
Biçimseldir: dersin anlamsal doğruluğunu, ölçümün gerçekten koşulduğunu veya
sonucun ilgili committe üretildiğini denetlemez. `DEVIR` satırı `SURUM.md`
içindeki `Kanonik OLGU-06 DEVIR:` kaydından okunur.

`OLGU-06` ile `OLGU-04` aynı şey değildir:

- `OLGU-06` yalnız `DERSLER` satırlarındaki commit hash'lerini denetler.
- `OLGU-04` kamu ağacında `attestation.json` kanıtını `tools/kanit_dogrula.py`
  ile doğrular; yerel profilde yalnız Git HEAD'ini `OZEL_AGAC` olarak raporlar.
- `OLG-1` `OLGULAR.md` makine bloğunu ve attestation bağını doğrular.
- `OLGU-03` `OLGULAR.md` içindeki `lab_surum` ile `SURUM.md` sürümünü
  karşılaştırır.

Pratik kural: mekanizma yolunu değiştiren her commit kendi `DERSLER` satırını
ister. Satır bir sonraki commit'te yazılabilir; hash kendinden önce
hesaplanamaz. Hash eksikse `OLGU-06` `DERS_KAYDI_EKSIK commit=<hash>` ile
kırmızı kalır. Bu belgeyi ekleyen commit de proje kuralına tabidir: commit
mekanizma sayılıyorsa `DERSLER` satırı aynı pencerede yazılır; `OLGU-06`
sonucu bunu söyler.

İki defter 216'nın dışındadır ama planda ve public ağaçta kalır; `olgu_lint`
ve attestation onları ayrıca doğrular. `DERSLER` dosyasının işaretli son eki
(`<!-- OZEL-BACKPORT:BASLA -->` … `<!-- OZEL-BACKPORT:BITIR -->`) public
kopyaya yazılmaz; `yayinla` bu son eki kırpar, işaretler bozuksa fail-closed
durur.

## 6. Yedek ve geri alma

Aktarım public ağacı topluca değiştirir. Önce yedek alınır, sonra yazılır.
Aşağıdaki yedek kapsamı iki katmandır: Git geçmişi ve çalışma ağacı.

### 6.1 Ön koşullar

1. `git status --porcelain` boştur; yarım kalmış değişiklik yoktur.
2. Kuru koşu `PARITE: TEMIZ` verir.
3. `make kamu-lint`, `python3 tools/kanit_dogrula.py`,
   `python3 ATLAS_SABLONLAR/scripts/olgu_lint.py` ve
   `make yayin-manifesti-dogrula` temizdir.
4. Kaynak ağacın HEAD'i not edilir; manifestteki `kaynak_head` bu değerle
   aynı olmalıdır.

### 6.2 Yedek

```bash
STAMP=$(date +%Y%m%d-%H%M)
git tag "yedek/yayin-$STAMP"
git branch "yedek/yayin-$STAMP" HEAD
git clone --no-hardlinks . "/tmp/atlas-yedek-$STAMP"   # yalnız izlenen geçmiş
tar -czf "/tmp/atlas-yedek-$STAMP-calisma.tar.gz" \
  --exclude=.git .                                      # izlenen + izlenmeyen çalışma ağacı
git -C "/tmp/atlas-yedek-$STAMP" rev-parse HEAD
```

Kapsam:

- Tag ve dal, izlenen geçmişin iki bağımsız referansıdır.
- Klon yalnız izlenen içeriği taşır; izlenmeyen ve ignore edilmiş dosyaları
  **taşımaz**.
- `tar` arşivi çalışma ağacının tamamını taşır: izlenen, izlenmeyen ve ignore
  edilmiş dosyalar. `.git` hariçtir; geçmiş klonda ve tag'dedir.

Yedek adı, commit hash'i ve iki arşiv yolu yayın kaydına yazılır. Bu iki
katman birlikte "tam yedek" sayılır; klon tek başına tam yedek değildir.

### 6.3 Yazma ve doğrulama

```bash
python3 tools/yayinla.py --lab <kaynak-lab-koku> --uygula
git status --porcelain
git diff --stat
make kamu-lint
python3 tools/kanit_dogrula.py
python3 ATLAS_SABLONLAR/scripts/olgu_lint.py
make yayin-manifesti-dogrula
python3 ATLAS_SABLONLAR/scripts/atlas_selftest.py --sessiz
```

`--uygula` yalnız planı yazar; commit, push veya tag oluşturmaz. Kapılar
geçmeden commit edilmez. Manifest ve attestation aynı pencerede yenilenir;
attestation commit'i ayrı ve son commit olur.

### 6.4 Geri alma

**Commit öncesi, izlenen dosyalar:**

```bash
git restore --source="yedek/yayin-$STAMP" -- .
```

**Commit öncesi, izlenmeyen ve ignore edilmiş dosyalar:** `git restore`
bunları geri getirmez. Arşivden çıkar:

```bash
tar -xzf "/tmp/atlas-yedek-$STAMP-calisma.tar.gz" -C .
```

**Commit sonrası, geçmişi yeniden yazmadan:**

```bash
git revert <aktarim-commiti>
```

**Zorunlu geri dönüş** yalnız ayrı bir klonda ve yedek commit'e yapılır:

```bash
git -C "/tmp/atlas-yedek-$STAMP" reset --hard "yedek/yayin-$STAMP"
```

Kurallar:

- Paylaşılmış dalda `git reset --hard` veya `git push --force` kullanılmaz.
- `git clean -fd` **tüm** izlenmeyen dosyaları siler; `KORUNAN` koruması
  tanımaz. Bu yüzden yalnız ayrı klonda ve yedek arşivi alındıktan sonra
  kullanılır.
- `git restore --source` izlenmeyen dosyaları geri getirmez; eksik katman
  `tar` arşivinden çıkarılır.
- Geri alma sonrası kuru koşu yeniden `0/0/0` olmalıdır. Değilse kaynak ve
  public ağaç yeniden hizalanır; manifest ve attestation yenilenir.
- Yedek tag'i, dalı ve arşivleri yayın kaydı kapanana kadar silinmez.
- Public-only katman (`KORUNAN`, `KORUNAN_KOKLER`) geri alma sırasında da
  korunur; `yayinla` bu katmanı silmez.

### 6.5 Sınır

Bu belge yedek ve geri alma komutlarını tarif eder. 14 Aralık 2026
backport'unda dört belge, DEVIR ve lab `DERSLER` kopyası (altı dosya) yedeklendi; `make yayinla` 0/0/0 ölçüldü. Gerçek bir
aktarımda geri alma provası ayrı klonda yapılır; prova yapılmadan "geri
alınabilir" denmez.

## 7. Kısa kontrol listesi

- [ ] Kaynak HEAD not edildi; `ATLAS_LAB` doğru ağacı gösteriyor.
- [ ] `git status --porcelain` boş.
- [ ] Kuru koşu: `  planda=219 · yeni=0 · degisen=0 · ayni=219 · silinecek=0`, `PARITE: TEMIZ`, sır temiz.
- [ ] Tag, dal, klon ve çalışma ağacı arşivi alındı.
- [ ] `UYGULA=1` yalnız planı yazdı; commit/push/tag yok.
- [ ] Kapılar: `kamu-lint` 0, `kanit` TEMIZ, `olgu_lint` PASS, manifest PASS, `yayin-kapisi` 0, `dokuman` 0.
- [ ] Public `atlas_selftest` 146/146; yerel 145/145.
- [ ] Manifest 216/219, iki defter ve yeni DEVIR hariç, `parite 0/0/0`, sır temiz.
- [ ] Mekanizma commit'i ise `DERSLER` satırı yazıldı; `OLGU-06` PASS.
- [ ] Attestation yeni ağacı mühürledi; son commit attestation commit'i.
- [ ] Geri alma provası: yedek adı, hash, `git revert` ve `tar` komutu hazır.
