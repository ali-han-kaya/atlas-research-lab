# YAYIN PLANI — ilk kamu sürümü

Durum: **TASLAK — uygulanmadı.** Bu belge bir yayın sözleşmesidir; tag, GitHub
Release, DOI veya sürüm numarası oluşturmaz.

## Amaç ve kapsam

Bu plan beş çıktıyı tek bir sıraya bağlar:

1. imzalı veya açıkça işaretlenmiş git tag,
2. GitHub Release,
3. kaynak arşivi ve `SHA256SUMS`,
4. `CITATION.cff`,
5. Zenodo DOI ve DOI'nin sürüme bağlanması.

Kapsam yalnız **mekanizma deposudur**. Makale metni, PDF, DOCX, korpus, ham
veri ve kişisel oturum kaydı release asset'i olamaz. Bu sınır
[`YAYIN-SOZLESMESI.md`](YAYIN-SOZLESMESI.md) ile aynıdır.

## Mevcut durum — plan yazılırken ölçülen

| Gerçek | Değer | Sonuç |
|---|---|---|
| Depo | `github.com/ali-han-kaya/atlas-research-lab` | Public mekanizma |
| Yerel dal | `main` | Release adayı buradan çıkar |
| Güncel `SURUM` | `v1.7.424` | İlk aday `v1.7.425` olur |
| `v1.7.414` | `SURUM.md` içinde tarihsel satır | **Değiştirilmez** |
| `v1.7.414` kaynak commit'i | `4f7accec4186162782c01b2c8d71cf6044fc1f29` | Tarihsel kayıt |
| Mevcut tag | `v5.5.4` | Korunur; taşınmaz |
| Mevcut GitHub Release | `v5.5.4` | Korunur; silinmez |
| `CITATION.cff` | Yok | Release hazırlığında eklenir |
| DOI | Yok | İlk release'te yok; ayrı adımda alınır |
| `make dogrula` | PASS — 8/8 | Yerel ve temiz klonda ölçüldü |
| `make iddia` | BAYAT — 7 satır | `IDD-44` PASS; giriş IDD-02/03/22/23/33/44/48 değişti |
| `gh` | Var | Release için kullanılabilir |
| `gpg` | Var; anahtar ayrıca doğrulanır | İmzalı tag tercih edilir |

`IDD-44` kapandı: ham kanıt yalnız `incelenmedi`/`onay` ekseninde; aday
sayısı ayrı `--sayim` kontrolünde. Yerel backport 0/0/0: `make yayinla` ile
doğrulandı. Public CI bu adımı yeniden koşmaz; `make iddia` için gerekçeli
`sayisal_istisna` kayıtlı. `REL-04` açık: `make iddia` girişi BAYAT;
yenileme `make iddia-yaz` ile ayrı iş.

`v1.7.414` bir **tarihsel kayıttır**, güncel ağacın sürümü değildir. Güncel
ağaç `v1.7.424` taşır. Bu nedenle `v1.7.414` adını bugünkü `HEAD`e tag yapmak
sürüm yalanı olur. Plan, `v1.7.414` satırını ve o tarihsel commit'i olduğu
gibi bırakır.

## Sürüm kimliği

Varsayılan ilk yayın adayı:

```text
Lab sürümü:       v1.7.425
Tag adı:          v1.7.425
Release başlığı:  ATLAS Research Lab v1.7.425
Mekanizma:        ATLAS hattı v5.5.4
Lisans:           MIT
```

`v5.5.4` eski ATLAS hattı release'idir. **İlk yayın** ifadesi burada "bu depo
hattının ilk yayınlanabilir sürümü" demektir; GitHub'daki ilk release değildir,
çünkü `v5.5.4` zaten yayınlanmıştır.

### Sürüm kararı — fail-closed

- `REL-00`: Depo sahibi `v1.7.425` adını ve release tarihini yazılı olarak
  onaylar.
- Sahip "ilk yayın `v1.7.414` olsun" derse bu plan **durur**. Güncel `HEAD`
  `v1.7.424` taşır; bu ağaca `v1.7.414` etiketi koymak yasaktır. Yalnız
  `4f7acce` tarihsel commit'i ayrı bir çalışma ağacında yeniden doğrulanır;
  bu ayrı kayıt, güncel kapıların kapsamını iddia edemez ve ayrı bir sahip
  kararı ister.
- `v1.7.414` satırı, `SURUM.md` içindeki tarihsel satır ve `4f7acce` commit'i
  release sırasında değiştirilmez.
- `v5.5.4` tag'i, tag nesnesi ve GitHub Release'i değiştirilmez; yeni release
  yayınlandıktan sonra eski release "Latest" olmaktan çıkar, ama silinmez.
- `v1.7.414` satırı, `SURUM.md` içindeki tarihsel satır ve `4f7acce` commit'i
  release sırasında değiştirilmez.
- `v5.5.4` tag'i, tag nesnesi ve GitHub Release'i değiştirilmez; yeni release
  yayınlandıktan sonra eski release "Latest" olmaktan çıkar, ama silinmez.

## Ön koşullar

Release sorumlusu aşağıdakilerin hepsini doğrular. Herhangi biri başarısızsa
release başlamaz.

1. `main` dalı `origin/main` ile aynı commit'tedir.
2. Çalışma ağacı temizdir; izlenmeyen dosya ve stash yoktur.
3. Release commit'i, `SURUM.md` içindeki `Sürüm:` satırı `v1.7.425` olan commit'tir.
4. `v1.7.425` tag'i yerelde ve uzakta yoktur.
5. `v1.7.414` satırı ile `v5.5.4` tag/release'i değişmemiştir.
6. CI, release commit'inde yeşildir; yalnız yerel koşu yeterli değildir.
7. `CITATION.cff` doğrulanmıştır.
8. Release asset'lerinde makale, PDF, DOCX, korpus veya kişisel yol yoktur.

## Adımlar

### 1. Baseline'ı dondur

```bash
git fetch --tags --prune origin
git switch main
git merge --ff-only origin/main

BASE_1414=4f7accec4186162782c01b2c8d71cf6044fc1f29
BASE_LINE=$(git show "$BASE_1414:SURUM.md" \
  | grep -F -- '- v1.7.414 (22 Kasım 2026')
HEAD_LINE=$(git show HEAD:SURUM.md \
  | grep -F -- '- v1.7.414 (22 Kasım 2026')
test -n "$BASE_LINE"
test "$BASE_LINE" = "$HEAD_LINE"

git rev-parse v5.5.4
git rev-parse v5.5.4^{}
git cat-file -t v5.5.4
gh release view v5.5.4 --repo ali-han-kaya/atlas-research-lab \
  > /tmp/atlas-v5.5.4-before.txt
```

Beklenen tag nesnesi: `f0994933744b2598ed21afbb185307414dece980`.
Beklenen hedef commit: `58c2101eb291bdd87c906be9db1ba6557bb17b45`.
İki değer de release sonunda değişmemelidir. `4f7acce` commit'i ve ağacı
salt-okunur tarihsel kayıttır; bu plan onu etiketlemez veya taşımaz.

### 2. Sürüm ve belge hazırlığı

1. `SURUM.md` içindeki `Sürüm:` satırını `v1.7.425` ve gerçek tarihi
   taşıyacak şekilde güncelle; yeni değişiklik kaydı satırını en üste ekle.
2. `CITATION.cff` dosyasını depo köküne ekle. Şablon aşağıdadır.
3. `docs/RELEASE-NOTES-v1.7.425.md` dosyasını oluştur. Release notu şu
   başlıkları taşır: doğrulanan kimlik, kapı sonuçları, asset listesi,
   `v1.7.414`/`v5.5.4` koruma notu, DOI durumu ve ölçülmeyen maddeler.
4. `docs/DURUM.md` üretilmiş sayfaysa `make durum-yaz` ile yenile.
5. Sayısal iddia değiştiyse `make iddia-yaz`; değişmediyse dokunma.
6. `tools/yayin_manifest.json` içindeki `izinli` listesine `CITATION.cff`
   ve `docs/RELEASE-NOTES-v1.7.425.md` yollarını ekle. `CITATION.cff` kök
   dosyasıdır; release notu `docs/` altındadır.
7. `tools/yayinla.py` içindeki `KORUNAN` listesine release notu yolunu ekle;
   böylece aktarım onu silmez. `CITATION.cff` kök kapsamda olmadığı için
   `fazlalik` taramasına girmez, ama manifestte bulunur.
8. `CITATION.cff` ve sürüm değişikliğini ayrı commit yap.
9. `make yayin-kapisi` ve `make kamu-lint` ile yeni dosyaların manifestini
   doğrula. Bu adım geçmeden sonraki adıma geçme.

`CITATION.cff` şablonu:

```yaml
cff-version: 1.2.0
message: "Bu yazılımı kullanırsanız aşağıdaki künyeyi kullanın."
title: "ATLAS Research Lab"
abstract: >-
  A verification-first, multi-agent research lab. The public tree is the
  production mechanism; papers, corpora and session handoffs are excluded.
type: software
authors:
  - family-names: "Kaya"
    given-names: "Ali Han"
license: MIT
repository-code: "https://github.com/ali-han-kaya/atlas-research-lab"
url: "https://github.com/ali-han-kaya/atlas-research-lab"
version: "v1.7.425"
date-released: "YYYY-MM-DD"
keywords:
  - "research automation"
  - "verification"
  - "reproducibility"
  - "multi-agent"
```

Kurallar:

- `YYYY-MM-DD` gerçek release tarihidir; tahmin yazılmaz. Commit öncesi
  `! grep -q 'YYYY-MM-DD' CITATION.cff` ile yer tutucu kalmadığını denetle.
- ORCID, e-posta veya kurum **yalnız doğrulanmışsa** eklenir. Uydurulmaz.
- İlk release'te `doi` alanı **yoktur**. DOI alındıktan sonra ayrı sürümde
  eklenir; sahte veya yer tutucu DOI yazılmaz.
- `version`, tag adıyla aynı olmalıdır.

Doğrulama:

```bash
python3 -m venv /tmp/atlas-cff-venv
/tmp/atlas-cff-venv/bin/pip install --quiet 'cffconvert==2.0.0'
/tmp/atlas-cff-venv/bin/cffconvert --validate -i CITATION.cff
```

### 2b. Takip edilen attestation'ı mühürle

`make kanit` tracked dosyaya dokunmaz. Sürüm, `CITATION.cff`, release notu ve
manifest değiştikten sonra tracked attestation'ı açıkça yenile:

```bash
make kanit-yaz
git add attestation.json
git commit -m "kanit: v1.7.425 agacini muhurle"
git status --porcelain
```

Bu commit boş değilse ve `git status` temiz değilse sonraki adıma geçme.
Tag, bu commit'ten sonra atılır. Release sırasında kaynak dosya değişirse bu
adımı yeniden koş; eski attestation ile tag atılmaz.

### 3. Release adayı kapıları

Aşağıdaki komutlar aynı commit'te, temiz ağaçta koşar:

```bash
git diff --check
git fsck --full
make dogrula
make iddia
make yayin-kapisi
make kamu-lint
make makbuz-selftest
make kanit
make kanit-paket-dogrula
make kanit-dogrula
if [ -n "${ATLAS_LAB:-}" ]; then
  python3 tools/yayinla.py --lab "$ATLAS_LAB"
else
  echo "ATLAS_LAB yok: yerel parite atlandi; CI parite isi esas"
fi
```

Notlar:

- `make dogrula` **8/8** vermelidir.
- `make iddia` içinde `FAIL`, `BAYAT` veya `GIRDI BAYAT` olmamalıdır.
  `AG_GEREKLI`, `BEYAN` ve `OLCULMEDI` satırları PASS sayılmaz; varsa release
  notlarında adlarıyla yazılır. `IDD-44` PASS; `make iddia` BAYAT — 7 satır.
- `make yayin-kapisi` ve `make kamu-lint` **0 bulgu** vermelidir.
- `tools/yayinla.py --lab` yalnız `ATLAS_LAB` tanımlıyken koşar. Tanımlı
  değilse yerel parite atlanır; o zaman `make yayin-kapisi` ve CI parite işi
  esas alınır.
- `make kanit` çıktısındaki commit, tag atılacak commit olmalıdır.
- Bu koşular geçmeden tag atılmaz.

### 4. Deterministik arşiv ve checksum

Tag'i yerelde oluşturduktan sonra arşivi **tag'den** üret:

```bash
TAG=v1.7.425
tmp=$(mktemp -d)
mkdir -p "$tmp/release"

git archive --format=tar --prefix="atlas-research-lab-$TAG/" "$TAG" \
  | gzip -n > "$tmp/release/atlas-research-lab-$TAG.tar.gz"

cp attestation.json "$tmp/release/attestation.json"
```

Arşivin iki kez aynı baytları verdiğini ölç:

```bash
git archive --format=tar --prefix="atlas-research-lab-$TAG/" "$TAG" \
  | gzip -n > "$tmp/release/ikinci.tar.gz"
cmp "$tmp/release/atlas-research-lab-$TAG.tar.gz" \
    "$tmp/release/ikinci.tar.gz"
rm "$tmp/release/ikinci.tar.gz"
```

Arşiv içinde yasak içerik olmadığını denetle:

```bash
tar -tzf "$tmp/release/atlas-research-lab-$TAG.tar.gz" \
  > "$tmp/release/icindekiler.txt"
if grep -Eq '\.(pdf|docx|odt|tex|zip|7z|tar|gz)$' \
    "$tmp/release/icindekiler.txt"; then
  echo "YASAK UZANTI"
  exit 1
fi
tar -tzf "$tmp/release/atlas-research-lab-$TAG.tar.gz" >/dev/null
```

`SHA256SUMS` yalnız release asset'lerini listeler:

```bash
cd "$tmp/release"
shasum -a 256 "atlas-research-lab-$TAG.tar.gz" attestation.json \
  > SHA256SUMS
shasum -a 256 -c SHA256SUMS
```

Dosya biçimi: `<64 hex>  <dosya adı>`. `SHA256SUMS` kendisini listelemez.
Yüklenen asset kümesi ile bu dosya birebir aynı olmalıdır.

### 5. Tag

Tag, kapıları geçen **tam commit**e atılır. Başka bir commit'e veya `HEAD`
hareket ettikten sonra atılamaz.

```bash
TAG=v1.7.425
git tag -s "$TAG" -m "ATLAS Research Lab $TAG"
# GPG anahtarı yoksa: git tag -a "$TAG" -m "ATLAS Research Lab $TAG"
git cat-file -t "$TAG"
git tag -v "$TAG"          # yalnız imzalı tag'de
git push origin "$TAG"
```

Kurallar:

- İmzalı tag tercih edilir. İmza yoksa tag **annotated** olmalıdır ve release
  notlarında `tag_signed=false` yazılır. "İmzalı" denemez.
- Tag adı `v1.7.425` olmalıdır; `v1.7.414` veya `v5.5.4` yeniden kullanılmaz.
- Tag push edildikten sonra geri çekilmez; yanlışsa yeni sürüm çıkarılır.
- Tag hedefi ile `attestation.json` commit'i aynı olmalıdır.

### 6. GitHub Release

Önce **draft** oluştur; yayınlama ayrı ve açık bir karardır:

```bash
TAG=v1.7.425
gh release create "$TAG" \
  --repo ali-han-kaya/atlas-research-lab \
  --title "ATLAS Research Lab $TAG" \
  --notes-file docs/RELEASE-NOTES-v1.7.425.md \
  --verify-tag \
  --draft

gh release upload "$TAG" \
  "$tmp/release/atlas-research-lab-$TAG.tar.gz" \
  "$tmp/release/attestation.json" \
  "$tmp/release/SHA256SUMS" \
  --repo ali-han-kaya/atlas-research-lab

gh release view "$TAG" --repo ali-han-kaya/atlas-research-lab
```

Release notlarında şunlar bulunur:

- tag, commit, tree ve `attestation.json` SHA-256;
- `make dogrula` ve `make iddia` sonuçları;
- CI run bağlantısı;
- arşiv ve `SHA256SUMS` bağlantısı;
- `CITATION.cff` sürümü ve DOI durumu;
- `v1.7.414` ve `v5.5.4` kayıtlarının korunduğu notu;
- ölçülmeyen veya ertelenen maddeler, `OLCULMEDI` adıyla.

Draft denetimi geçince yayınla:

```bash
gh release edit "$TAG" \
  --repo ali-han-kaya/atlas-research-lab \
  --draft=false \
  --latest
```

Yayınlandıktan sonra asset değiştirilmez. Yeni asset gerekirse yeni patch
release çıkarılır.

### 7. Yayın sonrası doğrulama

Temiz bir dizinde:

```bash
TAG=v1.7.425
tmp=$(mktemp -d)
gh release download "$TAG" \
  --repo ali-han-kaya/atlas-research-lab \
  --dir "$tmp"

cd "$tmp"
shasum -a 256 -c SHA256SUMS
tar -tzf "atlas-research-lab-$TAG.tar.gz" | head
```

Sonra tag'i taze klonda doğrula:

```bash
git clone --branch "$TAG" --depth 1 \
  https://github.com/ali-han-kaya/atlas-research-lab.git /tmp/atlas-release-check
cd /tmp/atlas-release-check
make dogrula
```

`attestation.json` commit'i tag commit'iyle aynı değilse yayın geri çekilmez;
release notuna düzeltme yazılır ve yeni patch çıkarılır.

Eski release'in değişmediğini işlem sonunda yeniden ölç:

```bash
gh release view v5.5.4 --repo ali-han-kaya/atlas-research-lab \
  > /tmp/atlas-v5.5.4-after.txt
diff -u /tmp/atlas-v5.5.4-before.txt /tmp/atlas-v5.5.4-after.txt
```

Yeni release asset'lerini checksum dosyasıyla karşılaştır:

```bash
gh release view "$TAG" --repo ali-han-kaya/atlas-research-lab \
  --json assets \
  --jq '.assets | sort_by(.name)[] | [.name, .size, .digest] | @tsv'
```

Beklenen asset listesi: `SHA256SUMS`, `attestation.json` ve
`atlas-research-lab-v1.7.425.tar.gz`. Başka asset yoktur.

## GitHub Release kabul ölçütleri

| Kimlik | Ölçüt | Kanıt |
|---|---|---|
| REL-01 | `v1.7.414` tarihsel satırı değişmedi | `git show 4f7acce:SURUM.md` ve release commit'indeki `- v1.7.414 (22 Kasım 2026…` satırı boş değil ve birebir eşit |
| REL-02 | `v5.5.4` tag nesnesi, hedefi ve release'i değişmedi | `git rev-parse v5.5.4` = `f099493…`; `git rev-parse v5.5.4^{}` = `58c2101…`; `before/after` release çıktısı `diff` boş |
| REL-03 | Release commit'i temiz ve `origin/main` ile aynı | `git status --porcelain` boş; `git rev-parse HEAD` = `origin/main` |
| REL-04 | Kapılar geçti | `make dogrula` 8/8; `make iddia` FAIL/BAYAT yok |
| REL-05 | Yayın sınırı temiz | `make yayin-kapisi` 0; `make kamu-lint` 0 |
| REL-06 | Kanıt paketi tutarlı | `make kanit-paket-dogrula` ve `make kanit-dogrula` PASS |
| REL-07 | Tag doğru commit'te | `git rev-list -n 1 "$TAG"` = doğrulanan commit |
| REL-08 | Arşiv deterministik | iki `git archive | gzip -n` çıktısı `cmp` ile aynı |
| REL-09 | Checksum doğru | `shasum -a 256 -c SHA256SUMS` bütün satırlarda `OK` |
| REL-10 | Asset kümesi dar | yalnız arşiv, `attestation.json`, `SHA256SUMS`; yasak uzantı yok |
| REL-11 | `CITATION.cff` geçerli | `cffconvert --validate` PASS; `version` = `v1.7.425`; `doi` yok |
| REL-12 | Fresh clone doğrulandı | tag'den klonda `make dogrula` 8/8 |
| REL-13 | CI yeşil | release commit'inde `dogrula` işi yeşil |
| REL-14 | Release draft incelendi | `gh release view --json assets` üç asset verir; ad/boyut/digest `SHA256SUMS` ile aynı |

`REL-04` ve `REL-12` yerel olarak geçse bile CI yeşil değilse release
yayınlanmaz. CI `OLCULMEDI` verirse PASS sayılmaz.

## DOI planı

DOI ilk tag'e sonradan yazılmaz. İki aşama vardır.

### Aşama D1 — DOI'siz ilk sürüm

1. `v1.7.425` GitHub Release'i yayınlanır.
2. Zenodo'da GitHub hesabı bağlanır ve `atlas-research-lab` deposu etkinleştirilir.
3. Zenodo, yayınlanan release'i arşivler. **Version DOI** ve **concept DOI**
   ayrı ayrı kaydedilir.
4. DOI'ler doğrulanır; release notlarına yalnız gerçek DOI yazılır.

Bu aşamada `CITATION.cff` içinde `doi` alanı yoktur. DOI uydurulmaz.

### Aşama D2 — DOI'yi sürüme bağla

1. `CITATION.cff` içine **version DOI** eklenir.
2. `version` ve `date-released` yeni patch sürümüne (`v1.7.426`) güncellenir.
3. `SURUM.md` yeni sürüm satırını alır; `make dogrula` ve `make iddia` yeniden
   koşar.
4. Yeni tag ve GitHub Release yayınlanır. `v1.7.425` tag'i ve release'i
   değiştirilmez.
5. Zenodo'ya `v1.7.426` arşivi eklenir; eski version DOI korunur.

Alternatif olarak DOI ilk sürümde zorunluysa:

- Zenodo'da **önce rezervasyon** yapılır; DOI yazılır; sonra tag atılır.
- GitHub–Zenodo otomasyonu ile manuel rezervasyon aynı anda kullanılmaz.
- Rezervasyon tarihi ve DOI, release notlarında yazılır.

### DOI kabul ölçütleri

| Kimlik | Ölçüt | Kanıt |
|---|---|---|
| DOI-01 | DOI gerçek ve çözümleniyor | `https://doi.org/<doi>` 302 ile Zenodo kaydına gider |
| DOI-02 | Kayıt public | Zenodo kaydı giriş gerektirmeden açılır |
| DOI-03 | Künye doğru | başlık, yazarlar, sürüm, lisans MIT, release bağlantısı |
| DOI-04 | İki DOI ayrı | concept DOI ve version DOI karıştırılmaz |
| DOI-05 | `CITATION.cff` eşleşiyor | `doi` = version DOI; `cffconvert` PASS |
| DOI-06 | Eski sürüm korunuyor | `v1.7.425` ve eski DOI değişmedi |

DOI alınamazsa release yine yayınlanabilir; `CITATION.cff` DOI'siz kalır ve
release notunda `DOI: OLCULMEDI` yazar. Bu bir FAIL değildir, ama DOI iddiası
da değildir.

## Geri alma ve durdurma

- Tag atılmadan önce: commit'i geri al, tag yok.
- Tag atıldı, release yok: tag'i zorla taşıma; yeni tag adayı üret.
- Release yayınlandı: tag'i silme, release'i yeniden yazma. Hatalıysa yeni
  patch yayınla ve eski release'e düzeltme notu ekle.
- Checksum uyuşmazsa: release yayınlanmaz; arşiv yeniden üretilir.
- DOI alındıktan sonra: DOI silinmez; hatalı metadata yeni sürümle düzeltilir.
- `v1.7.414` veya `v5.5.4` üzerinde geri alma işlemi yapılmaz.

## İlk uygulama sırası — kısa liste

1. `REL-00` sürüm kararı.
2. `SURUM` + `CITATION.cff` + release notu hazırlığı.
3. Manifest ve `KORUNAN` güncellemesi; yeni dosyalarla `yayin-kapisi`.
4. `make durum-yaz`, `make iddia-yaz` (gerekliyse).
5. `make kanit-yaz`; tracked `attestation.json` commit'i.
6. `make dogrula`, `make iddia`, `make yayin-kapisi`, `make kamu-lint`.
7. `make kanit`, `make kanit-paket-dogrula`, `make kanit-dogrula`.
8. Tag; arşiv; `SHA256SUMS`; iki kez `cmp`.
9. Tag push; draft release; asset yükleme; draft denetimi.
10. Release yayınla; temiz klonda doğrula.
11. Zenodo DOI; `CITATION.cff` DOI'siz ilk sürümde kalır.
12. DOI'li yeni patch; eski tag/release'e dokunma.

## Açık kararlar

- `REL-00`: `v1.7.425` adı ve tarihi onaylanmalı.
- Yazarlık: ORCID/ kurum bilgisi **doğrulanmadan** eklenmez.
- DOI'nin ilk sürümde mi, `v1.7.426` patch'inde mi olacağı sahibin kararıdır.
- İmzalı tag anahtarı yoksa annotated tag kabul edilir; release notunda
  `tag_signed=false` yazılır.
