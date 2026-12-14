# docs/ — yayımlanan ölçüm ve öğrenim kayıtları

Geri dönüş: [depo README'si](../README.tr.md) · [kısa tur](ATLAS-KISA-TUR.md) · [vaka çalışması](VAKA-CALISMASI.md) · [yayın sözleşmesi](YAYIN-SOZLESMESI.md) · [backport sözleşmesi](BACKPORT-SOZLESMESI.md) · [English quickstart](EN/QUICKSTART.md)

Bu klasör laboratuvarın **kendi üzerine** tuttuğu kayıtları taşır: canlı koşu
ölçümleri, denetim raporları, ders defteri ve kanonik olgu tablosu. Amaç, deponun
"biz iyiyiz" demesi değil, **hangi sayının hangi komuttan geldiğini** göstermesi.

## Nedir, ne değildir

| Dosya | Ne taşır |
|---|---|
| `OLGULAR.md` | Kanonik sayısal olgu tablosu. Çelişkide bu tablo kazanır; her satır birincil kayda bağlıdır. `atlas_selftest` bu dosyayı okur. |
| `DERSLER_v1_2026-08-30.md` | Öğrenim defteri: kabul **ve** reddedilen düzeltmeler, Δ_içeride / Δ_dışarıda ile. Reddedilen düzeltme yeniden açılmaz. |
| `OLCUM-01…07` | Canlı koşu ölçümleri: izin globlarının gerçek davranışı, tam koşu, düzeltme sonrası ölçüm, taze kurulum taraması, maliyet tahmini ↔ gerçekleşen. |
| `DENETIM-*` | Laboratuvarın kendisine yapılmış tam tarama ve sıfır gözle denetim raporları. |
| `MUTASYON_KOSUM.md` | Mutasyon koşusu: kural gerçekten yakalıyor mu, yoksa süs mü. |
| `CORRIGENDUM-*` | Kendi hatasının ilanı ve düzeltmesi. |

## Neden ayrı bir temiz depo

Bu depo, aynı laboratuvarın **özel** çalışma deposunun (`ATLAS_Research_Lab`,
artık **arşivli / salt okunur**) yayımlanabilir kısmıdır. Sıfırdan yeni bir depo açılmasının üç nedeni var:

1. **Kapsam:** özel depo üretilmiş makaleleri, konu korpuslarını ve oturum
   devirlerini taşır. Bu depo yalnız **mekanizmayı** taşır.
2. **Temiz geçmiş:** özel deponun 924 commit'lik tarihçesi yayımlanmaması gereken
   içerik ve bir kimlik bilgisi kaydı taşıyor. Geçmişi yeniden yazmak yerine temiz
   bir tarihçe başlatıldı; böylece buradaki her satır **bilinçli bir aktarım**.
3. **Lisans ve niyet:** özel depo kişisel çalışma sözleşmesine bağlıydı; bu depo
   MIT lisanslıdır ve başkasının kullanımına açıktır.

Eski depo arşivlendiği için push kabul etmez; tarihçeler **birleştirilmez**.
Aktarım yolu `tools/yayinla.py` ve kapsam tablosudur (aşağıda).

## Parite notu — 2026-11-23

Bu depo özel çalışma kopyasının yayımlanabilir kopyasıdır ve parite tamdır:
`planda=219 · yeni=0 · degisen=0 · ayni=219 · silinecek=0`. Eski `arsiv`
remote'u (`ATLAS_Research_Lab`) `7948525`te durur; oradan bu depoya bir aktarım,
43 dosyada attestation ve kanıt araçları, OLGULAR/model politikası ve DERSLER
iyileştirmelerini geri alır. Bu yüzden aktarım yönü tek yönlüdür: özel çalışma
kopyası → bu depo.

## Yayın kapsamı

**Dahil:** hatların mekanizması (ajanlar, komutlar, şablonlar, kapı betikleri),
üç öz-test paketi, mutasyon bataryası (`tools/mutasyon_bataryasi.py`), Toolkit v4
çekirdeği, kusurlu örnek koşu (`DENEME/`), yukarıdaki ölçüm ve ders kayıtları.

**Hariç — ve neden:**

| Ne | Neden |
|---|---|
| Laboratuvarın ürettiği makaleler, kitapçıklar, PDF'ler | Bu depo **üretim mekanizmasıdır**, ürün arşivi değil. |
| Konu korpusları (`KOMUT_TOOLKIT_v4/yahudikaynaklar/`, `moschiach/`, `sebatay-sevi-kaynaklari/`) | Araştırma malzemesi; mekanizmanın parçası değil. |
| `projeler/` | Devam eden/yayımlanmamış çalışmalar. |
| `docs/DEVIR-*` (oturum devirleri) | Kişisel çalışma bağlamı taşır; en az biri **kimlik bilgisi** (veritabanı bağlantı dizesi) içerir. Böyle bir dosya hiçbir koşulda yayımlanmaz. **Tek istisna:** kapıların pinlediği kanonik OLGU-06 devri `DEVIR-2026-09-03-1945-AUD-06-07.md` — kimlik bilgisi içermez, sürüm satırı ve OLGU-06 lint'i ona bağlıdır. |
| `SURUM.md` dışındaki iş günlükleri | `SURUM.md` **dahildir** (kapılar sürüm satırını oradan okur); proje-özel devir ve iş kayıtları hariçtir. |
| `gate/FINAL-GATE-*.json` | Bir **projenin** kapı hükmü; mekanizmanın değil. |
| `DENEME/gate/FINAL-GATE-v5.5.json` | **Bilinçli istisna:** kök `gate/` hükmü dışlanır, bu dosya ise `DENEME/` fikstürünün içindedir ve dondurulmuş yanlış `PASS`in kanıtıdır. Makale metni taşımaz (ölçüldü: `silat/makale` desenlerinde 0 eşleşme); yalnız kapı sayıları ve tarih. |
| Kök `scripts/` (kişisel exocortex bataryası) | 33 dosya yayımlanmayan `SKILL.md`'yi okur; ayrıca sahibinin mutlak yolunu (`KOK = '<ev-yolu>/…'`) taşıyordu. Laboratuvarın kendi mekanizması ATLAS/KOD ağaçlarındaki `scripts/` klasörlerindedir; bu küme kişisel çalışma sözleşmesine aittir (kendi başlığı: *Proprietary*). |
| `silat-makale` gibi proje adları | Yalnız kod **yorumlarında** ("hangi gerçek koşuda ölçüldü" kanıtı) ve `SURUM.md` bakım kaydında geçer. Makale metni, PDF, veri dosyası yoktur; adı silmek ölçümün kanıt izini silmek olurdu. |

Bu sınır yüzünden `DERSLER` ve ölçüm dosyalarındaki bazı atıflar yayımlanmayan
devir dosyalarını gösterir. Bu bir kırık bağ değil, **bilinçli yayın sınırıdır**:
kayıt yerinde durur; bu atıflar arşiv notudur, `OLG-1` kanıtı değildir.

## Mutasyon bataryası

Öz-test "kapı kodu doğru mu" sorusunu sorar; mutasyon bataryası başka bir soruyu
sorar: **kapı, tanımlı sözleşmesini gerçekten uyguluyor mu.** Her vaka kendi geçici
kopyasında çalışır ve iki sözleşmeden birini ölçer:

1. **Temiz taban (ortak ön koşul)** — ihlalsiz kopyada kapı `rc=0` vermeli ve hedef
   bulgu tabanda **bulunmamalıdır**.
2. **Tek ihlal** — aynı kopyada yalnız o kuralı kıran değişiklik yapılır.
3. **Hata vakası** — kapı `rc!=0` vermeli ve yalnız hedef kural kimliğini basmalıdır.
   **Beklenen-bulgu vakası** — kapı `rc=0` dönebilir; ancak hedef uyarı/bulgu işareti
   mutasyon sonrası çıktıda görünmelidir.

Temiz taban veya sözleşme eksikse vaka `ATESLEMEDI` / `TABAN_KIRIK` olarak raporlanır
ve betik `rc=1` ile çıkar. Güncel katalog **149 vaka = 119 ateşleyen (111 HATA + 8 TERMINAL)
+ 30 beklenen-bulgu**; 122 doğrulanan kuralın 95'i ateşleyen vakayla, 25'i yalnız
beklenen-bulgu sözleşmesiyle kapsanır. Ölçülen kurallar ve katmanları çıktıda ada basmadır.

**Neyi ölçmez:** kuralın *doğru tasarlandığını* ölçmez — yalnız kodun o ihlali
yakaladığını ölçer. Mutasyon uygulanamazsa (desen bulunamazsa) bu da sessiz
geçmez, `MUTASYON_UYGULANMADI` olarak kırmızı sayılır.

## Sentetik temiz teslim ve kenar fikstürleri

`make temiz-teslim`, `DENEME/`'ye dokunmadan makale metni taşımayan sentetik bir
teslim kökü kurar. Kök 22 zorunlu SCOPE-ID başlığını, PROVENANCE satırlarını ve
sentetik FIX kayıtlarını taşır; gövdesinde makale paragrafı, kaynakça, DOI veya
alıntı yoktur. Ardından temiz kökten beş kenar kökü türetir. Her kök iki gerçek
komutla ölçülür: `tools/demo.py --kok <kök>` ve
`scripts/check_integrity.sh --full`. Fikstürler `tempfile` altında üretilir;
`DENEME/` yalnız betik kopyalamak için okunur.

| Fikstür | `demo` | `check_integrity --full` | Ne ölçülür |
|---|---:|---:|---|
| `temiz` | 0 | 0 | Meşru teslim: iddia == kanıt, mutabakat PASS, tüm fazlar PASS |
| `eksik-kanit` | 1 | 0 | Manifestin "UYGULANMIŞ" dediği FIX MASTER'da yok |
| `hayalet-kanit` | 2 | 0 | MASTER'da manifestoda tanımsız FIX-ID var |
| `sahte-2b` | 2 | 0 | Gate 2B, MASTER'da kanıtı olmayan FIX'i KANITLI ilan ediyor |
| `bozuk-final` | 2 | 1 | FINAL-GATE JSON'u okunamıyor |
| `eksik-kapsam` | 0 | 1 | Zorunlu SCOPE-ID MASTER'da başlık olarak yok |

Son iki satır, `demo`'nun kapsamadığı yapısal kapıyı; ilk üç kenar ise
`check_integrity`'nin kapsamadığı kanıt mutabakatını ayrı katmanda gösterir.
Temiz kökün `rc=0` sonucu, `DENEME/`'nin kırmızı regresyonundan bağımsız bir
meşru teslim kanıtıdır; `DENEME/` fikstürü değişmez.

## CALISTIRILMADI kalemler

`make dogrula` üç öz-test paketini koşar. Standart koşuda bu depoda
`CALISTIRILMADI` kalem **yoktur**: `OLG-1` artık aşağıdaki `attestation.json`
kanıtıyla koşar. `CALISTIRILMADI` yalnız `--hizli` veya model kataloğu yokluğu
gibi gerçekten ölçülemeyen kalemlerde basılır — `PASS` değil, `KOSULLU` da
değil: o kalem koşmadı ve **hükme sayılmaz**.

Koşul serttir: kalan **bütün** test kimlikleri açık listenin içinde olmalı ve
beklenen kanıt dizgisi çıktıda görünmelidir. Liste dışı tek bir test kalırsa
hüküm `FAIL`'dir; gerekçe başka bir hatayı örtmez.

| Test | Neyi ölçer | Neden koşmuyor | Nerede koşar |
|---|---|---|---|
| `MOD-1`, `MOD-2` (ATLAS + KOD) | Ajan `model:` satırları katalogda geçerli mi | Katalog makineye bağlı (`~/.cache/opencode/models.json`) | `ATLAS_MODEL_KATALOG=<yol>` verilerek |

**Determinizm.** Bu ağaçta `make dogrula` çıktısı yalnız deponun içeriğine ve git
geçmişine bağlıdır: aynı commit'in iki temiz klonu aynı satırları basar. Yerel
makinenin `~/.cache` durumu bu satırları değiştirmez.

Ölçülen: bu ağaçta ATLAS ve KOD öz-testleri [`DURUM.md`](DURUM.md)deki güncel
sayılarla geçer; `make dogrula` **8/8** verir ve T1 artık `CALISTIRILMADI` değildir.

**Model kataloğu depoda sabittir:** `tools/model_katalog.json`. MOD-1/MOD-2
yaşayan kataloğa değil bu **allowlist anlık görüntüsüne** bakar; böylece KOD
sayısı runner'da da aynı çıkar. Canlı katalogla denetim isteğe bağlıdır:
`ATLAS_MODEL_KATALOG=~/.cache/opencode/models.json make dogrula`.

Sabit allowlist'in models.dev'de hâlâ geçerli olup olmadığını ölçen canlı kapı
`make katalog-kontrol`tür. Ağ gerektirir; **CI dışında**, elle/yerel koşulur;
CI yalnız çevrimdışı `make katalog-selftest` testini `make dogrula-ci` üzerinden
çalıştırır. Canlı kapı yalnız allowlist'i değil, `profiller.bedava` altındaki on
rolü de canlı kayıtla karşılaştırır. Eksik/çelişkili kayıt veya bedava koşulu
ihlali `rc=1`, ölçülemeyen ağ/JSON `rc=2` ve **`OLCULMEDI`**dır; PASS sayılmaz.
Append-only `docs/KOD_BEDAVA_KATALOG_KAYDI.jsonl` defterine satır, `--kayit`
verilen ölçümde yazılır; standart yol `make katalog-kontrol`tür ve hedef
varsayılan olarak `KAYIT_ARGS=--kayit docs/KOD_BEDAVA_KATALOG_KAYDI.jsonl`
geçirir. Haftalık kanarya doğrudan `python3 tools/katalog_kontrol.py`
çalıştırdığı ve `--kayit` vermediği için deftere satır eklemez; `--kayit`
olmadan doğrudan çağrı da yazmaz. `--kayit <yol>` ayrı dosyaya yazar. Kanonik kod `KOD_SABLONLAR/scripts/katalog_kontrol.py`;
labdaki `tools/katalog_kontrol.py` yalnız ince uyumluluk girişidir (GNU make
tarif hatasını 2'ye çevirir).

Farkın nereden geldiği ölçüldü (19 Kasım 2026): aynı 9 modellik içerik başka bir
yolda **174/174**, yerel tam katalog (390 model) **174/174**, katalog yok **170/174**
(`K8-1`, `K8-2`, `O3-09c`, `O3-09d`). Yani fark makineden değil **katalog
içeriğinden** geliyordu; sabit katalog bu değişkeni kaldırdı.

CI aynı kuralları kullanır: `make dogrula-ci` için ayrı muafiyet yoktur; iki kipin
çıktısı başlık dışında birebirdir.

Neden attestation: testler sağlam; eksik olan kamu ağacında yeniden üretilebilir
bir ağaç kanıtıydı. Bu ağacın kendi `attestation.json`'ı, tarihsel commit
zincirinin yerine geçen **tek** kamu kanıtıdır; sahte commit çıpası yoktur.
Ayrıntı aşağıdaki bölümdedir.

## Ağaç kanıtı — `make kanit`

`make kanit`, bu depodaki **gerçek HEAD commit'ini** ve izlenen dosyaların
sha256'sını varsayılan olarak ignored `kanit-cikti/attestation.json` içine yazar.
Tracked `attestation.json` yalnız açıkça `make kanit-yaz` (veya
`--cikti attestation.json`) çağrıldığında yenilenir. Aynı üretimde makine-okur
bir **doğrulama paketi** de oluşturulur. Özel ağacı okumaz, ağa bağlanmaz;
`OLG-1`'in canlı kanıt setine bağımlı değildir. Betik yalnız **temiz izlenen
ağaçta** çalışır: `attestation.json` dışında commit edilmemiş değişiklik varsa
`KIRLI_AGAC` ile durur.

| Alan | Anlam |
|---|---|
| `schema` | `ATLAS-KANIT/v1` |
| `commit` | Üretim anındaki gerçek HEAD (40 hex) |
| `tree` | O commit'in Git ağaç nesnesi (40 hex) |
| `files[]` | İzlenen her dosya: `path`, `mode`, `size`, `sha256` |
| `tree_sha256` | `files[]` üzerinden deterministik sha256 |
| `tool_versions` | Üretim ortamının Python, OS, mimari, platform, `requirements-dev.txt` SHA-256'sı, `pip freeze` hash'i ile Make/Git sürümleri |
| `scope` | Kapsam ve `attestation.json` istisnası |
| `chain` | Önceki attestation kayıtlarının hash zinciri, `height`/`head_sha256` ve üretim anındaki CI `run_id`/`artifact_digest` alanları |

`attestation.json` kendini kapsamaz. `commit` alanı, dosyayı ekleyen commit
değil, üretimin yapıldığı HEAD'dir; böylece commit hash'i kendi içeriğine bağlı
değildir ve hash döngüsü oluşmaz. Kapı, bu commit'in gerçekten var olduğunu ve
HEAD'in atası olduğunu `git` ile doğrular; **sahte commit çıpası yoktur**.

`make kanit-dogrula` fail-closed doğrular:

| Kod | Kural |
|---|---|
| `KANIT-00` | Dosya yok/okunamadı — kapı açılmaz |
| `KANIT-01` | Şema, alan, tip veya hash biçimi geçersiz |
| `KANIT-02` | Commit yok, HEAD'in atası değil veya tree uyuşmuyor |
| `KANIT-03` | Kayıtlı dosya hash'leri commit ağacıyla uyuşmuyor |
| `KANIT-04` | `tree_sha256` yeniden hesapla tutmuyor |
| `KANIT-05` | Güncel HEAD ağacı kayıtlı ağaçtan farklı (sürüklenme) |
| `KANIT-06` | İzlenen ağaç kirli (`attestation.json` dışında) |

`KANIT-07 ORTAM_FARKLI` bir uyarıdır: ortam parmak izi kayıtlı ortamdan
farklıysa `make dogrula` farkı gösterir; ağaç kanıtı geçerli kalır. Dört eski
alanlı (`python`, `git`, `make`, `platform`) v1 kayıtlar `ESKI_PARMAK_IZI`
uyarısıyla kabul edilir; bu kayıtlarda parmak izi yoktur.

`make kanit-negatif` bu kodların her birini geçici klonda gerçek bozulmayla
ateşler. Batarya `make dogrula`nın ön koşuludur; yerel koşu da CI ile aynı
KANIT-00..07 kapsamını görür. Sayılan sekiz kaleme eklenmez; hüküm sekiz
kalemde kalır.

### Kanıt zinciri — `make kanit-dogrula`

`attestation.json` tek başına bir ağacı gösterir; zincir, bu kaydın **önceki
kayıtlarla** bağını gösterir. Her yeni attestation, kendinden önceki attestation
dosyalarının sha256'sını `chain.records` içinde taşır. `records` sıralıdır; her
kayıt öncekinin `record_sha256` değerini taşır ve `head_sha256` son kaydı
adlandırır. Böylece tek bir eski kayıt değişirse sonraki kayıtların hash'i tutmaz.

Bağımsız doğrulayıcı `tools/kanit_zinciri.py` yalnız stdlib ve `git` kullanır;
`kanit.py` veya `kanit_dogrula.py`den import etmez. `make kanit-dogrula` önce
mevcut ağaç kapısını, sonra bu doğrulayıcıyı koşar:

```bash
python3 tools/kanit_zinciri.py --kanit attestation.json
```

Doğrulayıcı her kaydı git geçmişindeki gerçek `attestation.json` baytlarıyla
karşılaştırır; eksik kayıt, bozuk `record_sha256`, yanlış `previous_record_sha256`
veya kapsam dışı bir eski kayıt `ZINCIR-*` ile kırmızı olur. İlk zincir kaydı
eski (zincirsiz) bir attestation ise o kayıt sınır kabul edilir; ondan önceki
tarih bu zincirin kapsamı dışındadır.

CI'da artifact digest'i ancak yükleme tamamlandıktan sonra oluşur. Attestation
kendi artifact'ının içinde olduğu için digest'i kendi içine yazamaz (hash
döngüsü). Bu yüzden ayrı bir **CI mührü** üretilir:

```bash
python3 tools/kanit_zinciri.py --muhurle \
  --kanit kanit-paketi/attestation.json \
  --muhur kanit-paketi/zincir-muhru.json \
  --run-id "$GITHUB_RUN_ID" --artifact-digest "$ARTIFACT_DIGEST"
python3 tools/kanit_zinciri.py \
  --kanit kanit-paketi/attestation.json \
  --muhur kanit-paketi/zincir-muhru.json \
  --run-id "$GITHUB_RUN_ID" --artifact-digest "$ARTIFACT_DIGEST"
```

Mühür `ATLAS-KANIT-CI-MUHRU/v1` şemasındadır: attestation sha256'sı, commit,
`tree_sha256`, zincir `height`/`head_sha256`, `run_id` ve artifact digest'i tek
nesnede taşır. CI bu dosyayı `atlas-kanit-zinciri` artifact'ına yükler. Mühür,
attestation'ın kendisini değil, yüklenen paketin digest'ini bağlar; paket ve
mühür birlikte indirilip bağımsız doğrulanabilir.

### CI imzalı kanıt — `ci-kanit.json`

CI, paket yüklendikten sonra `tools/kanit_zinciri.py --ci-kanit` ile
`ATLAS-CI-KANIT/v1` kaydı üretir. Kayıt şunları tek yerde taşır: GitHub run
kimliği ve workflow ref'i, commit/tree, attestation ve zincir başlığı, paket
artifact digest'i, `sonuc.json`/`makbuz.json` hash'leri ve her doğrulama
komutunun ham son satırı. Böylece imza yalnız bir dosyayı değil, paketin
ölçtüğü sonucu da bağlar.

Üretici, `GITHUB_SHA` ile paketteki attestation commit'ini eşleştirir; eşleşmezse
kayıt yazılmaz. Kayıt paket dizinine değil `ci-kanit/ci-kanit.json` yoluna
yazılır; böylece paketin `manifest.sha256` kapsamı bozulmaz. CI imzadan önce
kaydın şemasını, manifest hash'lerini ve komutların `makbuz.json` ile birebir
bağını `--ci-kanit-dogrula` ile denetler. Kayıt, `actions/attest@v4` ile
GitHub'ın Sigstore tabanlı artifact attestation'ı kullanılarak imzalanır.
Predicate türü
`https://atlas.dev/attestation/ci-kanit/v1`; imza ve sertifika Sigstore
bundle'ındadır. CI aynı işte `gh attestation verify` çalıştırır; imza,
workflow kimliği ve predicate türü tutmazsa iş kırmızı olur. PR'larda imza
üretilmez; fork PR'i kendi kanıtını imzalamamalıdır.

Yerel `attestation.json` değişmez. `atlas-ci-kanit` artifact'ı
`ci-kanit/ci-kanit.json` ile Sigstore bundle'ını taşır; `atlas-kanit-paketi`
artifact'ındaki digest ile birlikte indirilip doğrulanabilir. İndirilen kayıt ve
bundle için:

```bash
gh attestation verify ci-kanit.json --repo <owner/repo> \
  --bundle ci-kanit.bundle.jsonl \
  --predicate-type https://atlas.dev/attestation/ci-kanit/v1 \
  --signer-workflow <owner/repo>/.github/workflows/dogrula.yml
```

Ardından `ci-kanit.json` içindeki `package.artifact_digest` değeri, indirilen
paket artifact'ının digest'iyle; `commands` alanı da paketteki `makbuz.json`
komutlarıyla karşılaştırılır. `--ci-kanit-dogrula` bu karşılaştırmayı paket
verildiğinde yapar ve komut kimliği, çıkış kodu, durum, ham satır ve hash'lerin
birebir eşleşmesini ister.

**Ne kanıtlar:** kayıt gerçek bir commit'ten üretilmiştir; o commit'in ağacındaki
dosyaların sha256'ları kayıttakiyle aynıdır; kapı çalıştığı anda güncel HEAD
aynı ağacı taşır (attestation dosyası hariç); araç sürümleri kayıtlıdır.

**Ne kanıtlamaz:** yerel `attestation.json` için imza, yazar/köken, dış zaman
damgası veya değiştirilemezlik yoktur; yazma yetkisi olan biri onu yeniden
üretebilir. Ayrı `ci-kanit.json` kaydı Sigstore ile imzalanır, ama bu yalnız CI
koşusunu ve paket bağlar; yerel dosyayı imzalamaz. Testlerin geçtiğini,
içeriğin doğru olduğunu, üretilen makalelerin varlığını veya `.git` dışındaki
izlenmeyen dosyaları kapsamaz. `tool_versions` üretim ortamını **tanımlar**: Python, OS/mimari,
`requirements-dev.txt` SHA-256'sı, `pip freeze` hash'i ile `make` ve `git`
sürümleri. Doğrulayıcı farkı `ORTAM_FARKLI` olarak gösterir; fark ağaç
kanıtını geçersiz kılmaz, yalnız ortamın aynı olmadığını görünür kılar.
`generated_at` bir beyandır; dış saatle doğrulanmaz.

### Taşınabilir doğrulama paketi

`make kanit`, ignored attestation'ı yazdıktan sonra sırasıyla `make dogrula`,
`make kapsam` ve `make iddia` komutlarını çalıştırır; çıktıları ve çıkış
kodlarını `kanit-paketi/` dizinine kaydeder:

| Yol | İçerik |
|---|---|
| `sonuc.json` | `ATLAS-DOGRULAMA/v1`: commit, ağaç, komut çıkış kodları, bulgu kimlikleri, dosya manifesti |
| `attestation.json` | Aynı üretimde yazılan ağaç kanıtının kopyası |
| `manifest.sha256` | Paketteki dosyaların SHA-256 listesi (`sha256  yol`) |
| `makbuz.json` | `ATLAS-MAKBUZ/v1`: her komutun argv'si, çıkış kodu, ham çıktı satırı ve log SHA-256'sı |
| `MAKBUZ.md` | Aynı paketten üretilen tek sayfalık insan-okur makbuz: commit/ağaç, ortam, iddia tablosu ve ham kanıt bağları |
| `komutlar/` | Her komutun ham stdout/stderr kaydı; adları sıra ve komut kimliğini taşır |

Şema `schemas/atlas-dogrulama-sonuc.schema.json` dosyasındadır. `sonuc.json`
komut başına `exit_code` ve `status` (`PASS`/`FAIL`/`ERROR`), `finding_ids`,
stdout/stderr özet hash'leri ve süre taşır; üst düzeyde toplu `exit_code`,
`verdict`, `findings[]` ve izlenen dosyaların SHA-256 manifesti bulunur.
Paket git'e eklenmez (`.gitignore`); taşımak için dizini kopyalamak yeterlidir.
`manifest.sha256` paket dosyalarını doğrular; attestation'ın kendisi ayrıca
`make kanit-dogrula` ile commit ve ağaca bağlanır. `makbuz.json`, aynı üretimde
koşan her komutun argv'sini, çıkış kodunu ve ham çıktı satırını commit/ağaç
kanıtına bağlar; `make makbuz-dogrula` bu bağı `sonuc.json`, attestation ve
`komutlar/` loglarıyla çapraz denetler (`PAKET-07..10`). `MAKBUZ.md` aynı
kaynaklardan üretilen tek sayfalık insan-okur makbuzdur; elle düzenlenmez,
`make makbuz` yeniler ve `make makbuz-dogrula` dosyayı yeniden üretip birebir
karşılaştırır. CI bu dosyayı `atlas-dogrulama-makbuzu` artifact'ına yükler.

Bir komut başarısız olursa paket yine yazılır, `verdict` `FAIL` olur ve
`make kanit` sıfır olmayan kodla çıkar. Varsayılan `make kanit` tracked
`attestation.json`ı değiştirmez; tracked kaydı commit etmek için ayrı ve açık
`make kanit-yaz` hedefi kullanılır. Yalnız attestation üretmek için
`python3 tools/kanit.py --paketsiz`; komut kümesini değiştirmek için `--komut`
yinelenebilir.

### Paketi bağımsız doğrulama

```bash
make kanit-paket-dogrula
make makbuz-dogrula
```

Bu komut `kanit-paketi/` dizinini tek başına okumaz; kanıt katmanlarını
birbirine bağlar:

1. `sonuc.json`, `schemas/atlas-dogrulama-sonuc.schema.json` ile JSON Schema
   doğrulamasından geçer.
2. Paket içindeki `attestation.json`, `tools/kanit_dogrula.py` ile gerçek
   commit/ağaç ve güncel HEAD üzerinden doğrulanır.
3. `manifest.sha256`, paketteki bütün dosyaları (kendisi hariç) kapsar; her
   satırdaki SHA-256 yeniden hesaplanır.
4. Her `komutlar/NN-<id>.stdout.txt` ve `.stderr.txt`, `sonuc.json` içindeki
   komut kaydıyla; çıkış kodu, bayt sayısı, SHA-256 ve `finding_ids` ile
   karşılaştırılır.
5. `MAKBUZ.md`, aynı kanıtlardan yeniden üretilir ve bayt bayt karşılaştırılır;
   elle eklenen satır veya değişen ham iddia satırı kırmızı olur.

Başarılı doğrulama şu satırları basar:

```text
PASS MAKBUZ
MAKBUZ.md: TEMIZ — paketteki kanitlardan birebir yeniden uretildi.
PASS MAKBUZ-MD
PASS PAKET commit=<paket commit> komut=<komut> dosya=<dosya>
PAKET: TEMIZ — sonuc semasi, attestation, manifest ve ham komut kayitlari tutuyor.
```

`make kanit-paket-dogrula` paket yoksa, `manifest.sha256` eksik/bozuksa veya
herhangi bir hash tutmuyorsa sıfır olmayan kodla çıkar. `jsonschema` bağımlılığı
`requirements-dev.txt` içinde sabittir; `make kur` sonrası kurulum yeterlidir.

CI bu paketi `dogrula` işinde üretir; `atlas-kanit-paketi` artifact'ı bütün
paketi, `atlas-dogrulama-makbuzu` artifact'ı tek sayfalık makbuzu taşır. CI
üretimi varsayılan `make kanit` ile yapılır; çıktı ignored
`kanit-cikti/attestation.json`a gider, böylece izlenen `attestation.json`
değişmez. Paket doğrulanmadan
ve `git status --porcelain --untracked-files=no` temiz görülmeden artifact
adımına geçilmez. İndirme ve aynı commit'te doğrulama:

```bash
RUN_ID=$(gh run list --workflow=dogrula.yml --branch=main --limit=1 --json databaseId --jq '.[0].databaseId')
INDIR=$(mktemp -d)
gh run download "$RUN_ID" -n atlas-kanit-paketi -D "$INDIR"
gh run download "$RUN_ID" -n atlas-dogrulama-makbuzu -D "$INDIR/makbuz"
python3 tools/kanit_paketi_dogrula.py --paket "$INDIR"
```

Artifact, `sonuc.json` içindeki commit'e bağlıdır; farklı bir HEAD'de paket
attestation'ı `KANIT-05` ile kırmızı olur. Üçüncü kişi kendi klonunda önce
`git fetch && git checkout <sonuc.json commit>` yapmalı, sonra yukarıdaki
doğrulamayı koşmalıdır. `gh` yoksa artifact GitHub Actions çalışma sayfasındaki
**Artifacts → `atlas-kanit-paketi`** veya **Artifacts → `atlas-dogrulama-makbuzu`**
bağlantısından da indirilebilir.

**Seçim — yol 1:** `OLG-1` emekliye ayrılmadı. `olgu_lint`, yalnız bu kamu
ağacındaki `attestation.json` dosyasını `tools/kanit_dogrula.py` ile doğrular ve
`OLGU-04`'ün commit zinciri çıpası yerine bu ağacın gerçek commit/tree kanıtını
kullanır. Böylece dış lab tarihçesi public ağaçta aranmaz; sahte commit çıpası
yazılmaz. `docs/OLGULAR.md` makine bloğundan tarihsel taban commit alanı,
mekanizma sayacı ve mekanizma listesi **çıkarıldı**; kamu kanıtı
`kamu_kaniti: attestation.json` ile adlandırıldı. Tarihsel tablo ve DERSLER
taşınları silinmedi; bunlar arşiv kaydıdır, OLG-1 kanıtı değildir. `OLG-06`
atlanmaz: eksik iki DERSLER satırı (`89fb3da`, `df0d083`) gerçek commit'lerle
eklendi ve `--dersler` PASS verir.

`attestation.json` yoksa `OLG-1` **`KANIT_YOK`** ile FAIL olur; dosya bozuksa
`KANIT_GECERSIZ` olur. İkisi de tarihsel commit denetimine dönmez ve
`CALISTIRILMADI` olarak gizlenmez. Negatif kontrol: attestation silindiğinde
`KANIT_YOK`, kayıtlı commit/tree bozulduğunda `KANIT_GECERSIZ` ve
`atlas_selftest` içinde `KALDI OLG-1` görülür. Makine bloğunda `kamu_kaniti`
eksikse veya şema `OLGULAR/v1` ise `olgu_lint` `OLGU-02 SEMA_GECERSIZ` ile
rc=1 verir; aynı geçici klon testi bu iki sentetik girdiyi de ölçer. Bu kontrol CI'da
`make olgu-negatif` ile geçici bir klonda her koşuda yeniden ölçülür; ana ağaç
değişmez.
`make dogrula` bu depoda **8/8** verir; T1 PASS'tir. Kod değişince tracked
`attestation.json` **`make kanit-yaz`** ile açıkça yenilenmelidir; `make kanit`
varsayılan olarak yalnız ignored çıktı üretir. `make kanit-dogrula` ve CI bayat
kaydı `KANIT-05` ile kırmızıya çevirir. `make kanit-dogrula` CI'da tam geçmişle (`fetch-depth: 0`)
koşar.

## Sabit model kataloğunu yenileme

`tools/model_katalog.json` canlı kataloğun kopyası değil, **yalnız aktif hatlarda
geçen** OpenRouter kimliklerinin allowlist'idir. Yenileme iki kümenin
kesişimidir: **aktif hat kaynakları ∩ models.dev**. Canlıdan bütün modelleri
almak MOD-1/MOD-2'nin "depoda geçmeyen model" disiplinini bozar.

KOD `bedava` profiline kimlik seçimi ve emekli kimlik değişimi daha sıkıdır:
[`KOD_BEDAVA_MODEL_POLITIKASI.md`](KOD_BEDAVA_MODEL_POLITIKASI.md).

**Aktif kaynaklar:** `ATLAS_SABLONLAR/.opencode/agent/`,
`KOD_SABLONLAR/.opencode/agent/`, iki `routing.profiles.json`, üç
`opencode.json` (kök, ATLAS ve KOD). `docs/`, `SURUM.md`, tarihsel `OLCUM-*`
ve test fikstürleri taranmaz: oradaki emekli kimlikler tarihsel kanıttır,
allowlist'e geri girmemelidir. Bu satırların aktif atıf taşımadığı ayrı
`make model-kimlik` kontrolüyle ölçülür. Yeni bir aktif ajan ağacı eklenirse
aşağıdaki `git grep` yol listesine de eklenir.

### Ne zaman yenilenir

- `python3 tools/katalog_kontrol.py` **rc=1**: allowlist'teki kimlik canlıda
  yok, `deprecated`, `reasoning`/`tool_call` değişmiş veya
  `profiller.bedava` koşullarından biri düşmüş. (`make katalog-kontrol` GNU
  make nedeniyle `rc=2` döndürür; kanonik ölçüm Python çıkışıdır.)
- Aktif kaynaklarda bir `model: openrouter/...` satırı eklendi, silindi veya
  değişti. Yeni kimlik katalogda yoksa `make dogrula` MOD-1/MOD-2'de kırmızıya
  döner; silinen kimlik "yalnız depoda geçen" kuralını bozar.
- models.dev'de allowlist'teki bir modelin yetenek bayrağı değişti (yine
  `rc=1`).

### Ne zaman yenilenmez

- `rc=0` ise: canlıda yeni modeller görünse bile dosya yenilenmez; allowlist
  bilinçli olarak dardır.
- `rc=2` ise: ağ/JSON ölçülemedi; sonuç `OLCULMEDI`dır, bayatlama bulgusu
  değildir.
- Yalnız `docs/`, `SURUM.md`, tarihsel `OLCUM-*` veya test fikstürleri
  değiştiyse: bunlar aktif model kaynağı değildir.
- Sadece `_kaynak` tarihi değişsin diye: tarih, gerçek yenileme günüdür.

### Haftalık kanarya

Aynı canlı kapı, required olmayan haftalık bir iş olarak da koşar:
`.github/workflows/katalog-canary.yml` (Pazartesi 04:00 UTC) yalnız
`python3 tools/katalog_kontrol.py` çalıştırır; `--kayit` vermediği için deftere
satır eklemez. PR/push hükmüne girmez ve
`make dogrula` ile mevcut CI hükmünü değiştirmez. `rc=1` kimlik/uyuşmazlık,
`rc=2` ölçülemedi demektir; ikisi de PASS sayılmaz ve iş, aynı başlıklı açık
issue'yu güncelleyerek (yoksa açarak) kırmızı kalır. Kanarya yalnız haber
verir; allowlist'i kendisi yenilemez — yenileme aşağıdaki tek komutla veya elle
adımlarla ve diff incelemesiyle yapılır. Elle tetikleme: `workflow_dispatch`.

### Tek komutla aday üret (1-4)

```bash
make katalog-yenile
```

Canlı kataloğu indirir, yalnız aktif kaynaklardan kimlikleri çıkarır, adayı
üretir ve adayı aynı anlık görüntüyle doğrular. **`cp` yapmaz:** aday ve diff
yollarını basar, `tools/model_katalog.json` değişmez. Ağ/JSON, kimlik çıkarma,
üretim, kontrol veya diff denetimlerinden biri başarısızsa hiçbir yerleştirme
yapılmaz. Yalnız `_kaynak` tarihi değişen aday incelemeye sunulmadan reddedilir.
Yerleştirme yine 4. adımdaki diff incelemesi ve açık onayla yapılır. Kanonik
çıkış kodu için `python3 tools/katalog_yenile.py`; GNU make, hedefin hatasını
2'ye çevirir.

### 1. Canlı kataloğu indir

```bash
curl -fsSL https://models.dev/api.json -o /tmp/models.dev-api.json
```

### 2. Yalnız aktif model kimliklerini çıkar

```bash
git grep -h -o -E 'openrouter/[A-Za-z0-9._:/-]+' -- \
  ATLAS_SABLONLAR/.opencode/agent \
  KOD_SABLONLAR/.opencode/agent \
  ATLAS_SABLONLAR/routing.profiles.json \
  KOD_SABLONLAR/routing.profiles.json \
  ATLAS_SABLONLAR/opencode.json \
  KOD_SABLONLAR/opencode.json \
  opencode.json \
| sort -u > /tmp/atlas-model-ids.txt
test -s /tmp/atlas-model-ids.txt
```

`git grep` yalnız **izlenen** dosyaları tarar; yeni ajan dosyası henüz
izlenmiyorsa önce `git add` yapın. Çıktıda emekli/tarihsel kimlik varsa yol
listesi yanlıştır; o kimliği kataloğa geri eklemeyin.

### 3. Canlı kayıttan allowlist'i üret

```bash
python3 tools/model_katalog_uret.py \
  --api-dosya /tmp/models.dev-api.json \
  --kimlik-dosya /tmp/atlas-model-ids.txt \
  --cikti /tmp/model_katalog.json
```

Araç eksik, `deprecated` veya bozuk tek bir kimlikte **hiçbir şey yazmadan**
`rc=1` verir; girdi okunamazsa `rc=2`. Eksik modeli canlı katalogdan
uydurmayın; önce aktif kaynak referansını düzeltin. Sözleşme
`make katalog-selftest` içinde sınanır.

21 Kasım 2026 canlı kontrolü: **9/9 kimlik geçerli**; aday depodaki katalogla
aynıydı (tek fark `_kaynak` tarihi), bu yüzden `cp` yapılmadı.

### 4. Üretileni aynı anlık görüntüyle doğrula, sonra yerleştir

```bash
set -euo pipefail

python3 tools/katalog_kontrol.py \
  --katalog /tmp/model_katalog.json \
  --api-dosya /tmp/models.dev-api.json

# diff 0 = fark yok, 1 = beklenen fark, 2+ = okunamadi/beklenmedik.
# Yalnız 1 devam eder; 0 veya 2+ cp'ye geçemez.
diff_rc=0
diff -u tools/model_katalog.json /tmp/model_katalog.json \
  > /tmp/model_katalog.diff || diff_rc=$?
case "$diff_rc" in
  1) : ;;
  0) echo 'HATA: beklenen katalog farki yok'; exit 1 ;;
  *) echo "HATA: diff okunamadi (rc=$diff_rc)"; exit 1 ;;
esac
test -s /tmp/model_katalog.diff
grep -q '^[+-][^+-]' /tmp/model_katalog.diff

# Yalnız _kaynak tarihi değişen fark anlamsızdır: inceleme onayına sunulmadan
# reddedilir. `e` yazmak bu kapıyı açamaz.
degisen=$(grep -cE '^[+-][^+-]' /tmp/model_katalog.diff || true)
kaynak=$(grep -cE '^[+-][[:space:]]*"_kaynak"[[:space:]]*:' /tmp/model_katalog.diff || true)
if [ "$degisen" -eq 2 ] && [ "$kaynak" -eq 2 ]; then
  eski_kaynak=$(grep -m1 -E '^-[[:space:]]*"_kaynak"[[:space:]]*:' /tmp/model_katalog.diff || true)
  yeni_kaynak=$(grep -m1 -E '^\+[[:space:]]*"_kaynak"[[:space:]]*:' /tmp/model_katalog.diff || true)
  eski_govde=$(printf '%s\n' "$eski_kaynak" \
    | sed -E 's/^-[[:space:]]*"_kaynak"[[:space:]]*:[[:space:]]*"//; s/",?[[:space:]]*$//; s/,[[:space:]]*[0-9]{4}-[0-9]{2}-[0-9]{2}$//')
  yeni_govde=$(printf '%s\n' "$yeni_kaynak" \
    | sed -E 's/^\+[[:space:]]*"_kaynak"[[:space:]]*:[[:space:]]*"//; s/",?[[:space:]]*$//; s/,[[:space:]]*[0-9]{4}-[0-9]{2}-[0-9]{2}$//')
  if [ "$eski_govde" = "$yeni_govde" ]; then
    echo 'HATA: yalniz _kaynak tarihi degisti; anlamsiz yenileme reddedildi'
    exit 1
  fi
fi

# İNCELEME KAPISI: diff'i açın. Yalnız beklenen model değişikliği varsa `e`
# yazın; boş veya başka cevap cp'yi çalıştırmaz.
read -r -p 'Diff beklenen model degisikligi mi? [e/H] ' onay
test "$onay" = 'e'
cp /tmp/model_katalog.json tools/model_katalog.json
```

Bu akışın fail-closed davranışı `make katalog-selftest` içinde geçici
fikstürlerle koşar: eksik aday, kontrol hatası, fark yokluğu, okunamayan diff
ve onaysız/yanlış onay hedef dosyayı değiştirmez; yalnız açık `e` onayı
kopyalar. Yalnız `_kaynak` tarihi değişen diff, inceleme sorusuna gelmeden
otomatik reddedilir (`HATA: yalniz _kaynak tarihi degisti...`); `e` yazmak bu
reddi aşamaz. Test, yukarıdaki bash bloğunu `docs/README.md`den birebir okur;
belge ile davranış ayrışırsa kırmızı olur.

Kontrol `rc=0` vermeden, diff 1 dışında kod döndürmeden veya inceleme onayı
olmadan `cp` yapmayın. Diff yalnız beklenen model değişikliğini göstermiyorsa
durun; dosyayı elle düzenleyerek farkı susturmayın.

### 5. Canlı ve depo kontrolleri

```bash
python3 tools/katalog_kontrol.py
make dogrula
git diff --check
```

`make dogrula` bu yayımlanan ağaçta 8/8 verir; T1 artık attestation ile koşar.
MOD-1/MOD-2 katalogdan geçiyor ve canlı kontrol `rc=0` ise değişiklik commit
edilebilir. Katalogla birlikte yalnız gerçekten değişen aktif referansları
commit edin; tarihsel `OLCUM`/`SURUM` satırlarını yenileme bahanesiyle yeniden
yazmayın.

## Emekli model kimliği — resmi istisna

19 Kasım 2026'da models.dev canlı kataloğundan kalkan eski Nemotron Super free
kimliği **silinmedi**: tarihsel ham satırlar kanıttır ve yeniden yazılmaz.
Eski kimliğin tam değeri, yerine geçen kimlik ve gerekçesi
`tools/model_kimlik_istisna.json` içindeki `emekli_kimlikler` kaydındadır.
Kimlik yalnız `SURUM.md`deki tarihsel sürüm satırında ve
`docs/OLCUM-01/02/03/06` ham komut/çıktı satırlarında yaşar.

İstisna **dosya adıyla değil, dosya + tam satır SHA-256'sıyla** verilir. Bir
tarihsel satır değişirse hash tutmaz, kayıt bayatlar ve kontrol kırmızı olur;
yeni bir tarihsel satır kendiliğinden muaf olmaz. Aktif kod, config, test ve
dokümanlarda eski kimliğe **sıfır atıf** zorunludur:

```bash
make model-kimlik   # python3 tools/model_kimlik.py --kontrol
make kamu-lint      # ozel mutlak yol/eski alan/sahte hash taramasi
make kamu-selftest  # kamu lint negatif fiksturleri
```

Kontrol `make dogrula`nın ön koşuludur (sayılan sekiz kaleme eklenmez): aktif
tek bir atıf veya bayat bir istisna hükmü FAIL eder. Tarama
`git ls-files --cached --others --exclude-standard` ile izlenen ve henüz
izlenmeyen (yok sayılmayan) dosyaları gezer. **Taranan adaylarda sessiz fark
yoktur:** her aday dosyanın ham baytları okunur; UTF-8 çözülen dosyalar satır
satır, çözülemeyen veya NUL içeren dosyalar ikili güvenli bayt aramasıyla
(UTF-8 + UTF-16LE/BE) ve **boyut sınırı olmadan** taranır. Okunamayan bir
dosya varsa ve `tools/model_kimlik_istisna.json` içindeki `onay` listesinde
gerekçesiyle kayıtlı değilse hüküm FAIL olur.

Gitignore'un yok saydığı dosyalar ayrı `--others --ignored --exclude-standard`
kümesiyle listelenir ve sessizce düşmez. Her biri aynı defterdeki `gorulmedi`
listesinde bir **desen + gerekçe** ile eşleşmelidir; eşleşmeyen tek dosya
`GORULMEDI … (gorulmedi listesinde yok)` ile FAIL eder. Eşleşen dosyalar
taranmış sayılmaz; `gorulmedi` olarak sayılır ve gerekçe sayısı raporda görünür.
Böylece "gördüğü küme" ile "incelediği küme" arasındaki fark ya açık bir
gerekçeye bağlıdır ya da hüküm kırmızıdır. PASS satırı
`aday=… · taranan=… · incelenmedi=… (onayli=… · onaysiz=…) · gorulmedi=… dosya (… gerekce) · onay=… kayit · aktif=0`
sayaçlarını taşır. `incelenmedi` onaylı atlamaları da kapsar; `onay` defterdeki
toplam kayıt sayısıdır ve `--envanter` aynı anlamı taşır. IDD-44 ham kanıtı yalnız
`incelenmedi`/`onay` eksenini taşır; aday sayısı ayrı `--sayim` kontrolündedir.

`onay` listesine yalnız istisna defterinin kendisi `tanim` olarak yazılabilir
(kimliği tanımlamak için onu taşımak zorundadır); defter taranır, eşleşmeleri
"tanım" sayılır. `okunamaz` kaydı yalnız gerçekten okunamayan dosya içindir ve
dosya okunabilir hâle gelirse "onay gereksiz" diye FAIL eder; yani hiçbir dosya
kendi kendini muaf ilan edemez. `--oztest` on yedi vakayı kanıtlar: temiz ağaç
(`incelenmedi=0`), tarihsel satırın muafiyeti, aktif metin, 4 MB üstü metin,
ikili dosya (UTF-8 + UTF-16LE), onaysız incelenemeyen dosya, gitignore'lu
dosyanın gerekçesiz görülmedi sayılmaması, gerekçeli görülmedi sayacı,
gerekçesiz `gorulmedi` kaydının defterde reddi, onaylı atlama
(onaylı/onaysız ayrımıyla), gereksiz onay, bozulan tarihsel
satır, aktif dosyaya tanım onayı, defterin kendi `tanim` onayının zorunluluğu,
aday sayımı denetimi, yeni belge eklenince IDD ekseninin sabit kalması ve PASS
raporunun `aday/taranan/incelenmedi/gorulmedi/onay/aktif` sayaçları.
Okunamayan dosya yolu gerçek ağaçta da ölçüldü: `chmod 000` →
`FAIL incelenmedi=1 (onayli=0 · onaysiz=1)`; aynı dosya `onay` listesine
gerekçesiyle eklendiğinde `PASS incelenmedi=1 (onayli=1 · onaysiz=0) onay=2`;
izin geri açıldığında `FAIL ONAY GEREKSIZ`; onay kaldırıldığında
`PASS incelenmedi=0 (onayli=0 · onaysiz=0) onay=1`.

Bu korumaların geri alınamaması `make mutasyon` içindeki yedi adlandırılmış
mutantla ölçülür: ikili bayt araması, 4 MB üstü sessiz atlama, onaysız
incelenemeyenin sessiz geçilmesi, tek genel onayın tüm incelenemeyenleri
kapsaması, defterin kendi tanım onayının silinmesi, defter tanım SHA-256'sının
doğrulanmaması ve PASS raporundan aktif sayacının çıkarılması. Her mutant
kapının kendi `--oztest`/`--kontrol` bulgusunu üretir; kural silinirse vaka
`ATESLEMEDI` olur ve batarya yeşil dönemez. Yeni bir emekli kimlik
eklenirse önce tarihsel satırlar değiştirilmeden deftere satır hash'leriyle
kaydedilir, sonra aktif atıflar temizlenir.

## Ağacı yenileme

```bash
python3 tools/yayinla.py --lab <LAB_KOKU>            # kuru koşu
python3 tools/yayinla.py --lab <LAB_KOKU> --uygula
make dogrula
```

Aktarım yalnız `tools/yayinla.py` içindeki **açık listede** yazan yolları taşır.
Listeye yeni bir yol eklemek bilinçli bir karardır: eklenen dosya bir daha
sır taramasından geçer ve bulgu varsa hiçbir şey yazılmaz.

Aktarımın iki mekanik kuralı vardır ve ikisi de ölçülebilir:

1. **Yol normalizasyonu.** Metin dosyalarında sahibin mutlak ev yolu öneki
   (`<ev-yolu>/…`) `~/` olarak yazılır. Ölçüm kaydının anlamı değişmez; klonlayan için sert
   referans kalmaz. Parite kontrolü **normalize kaynak ↔ ham hedef** üzerinden
   yapılır, yani bu dönüşüm bir farkı gizlemez.
2. **Ürün yasağı.** Planda `.pdf`, `.docx`, `.tex`, `.zip`, `.bundle` gibi üretilmiş
   ürün/arşiv uzantısı görünürse aktarım **hiç yazmadan** çıkar.

### Public katmanı koruması

`tools/yayinla.py`, bu deponun kendi public katmanını aktarımın dışında tutar.
`KORUNAN` kümesindeki yollar `fazlalik()` tarafından `SILINECEK` sayılmaz;
kaynak laboratuvarın planına da dahil edilmezler:

- Kök: `README.md`, `SECURITY.md`, `LICENSE`, `Makefile`, `.gitignore`.
- `docs/` altında: `docs/README.md`, `docs/DURUM.md`, `docs/IDDIA-OZET.md`,
  `docs/ATLAS-KISA-TUR.md`, `docs/YAYIN-SOZLESMESI.md`,
  `docs/KOD_BEDAVA_KATALOG_KAYDI.jsonl`, `docs/EN/ARCHITECTURE.md`,
  `docs/EN/QUICKSTART.md`, `docs/assets/demo-red.gif`.
- `KORUNAN_KOKLER`: `.github/` ve `tools/`.

`docs/` klasörünün tamamı korunmaz: yalnız yukarıdaki yollar korunur; listede
olmayan bir `docs/` dosyası planda yoksa `SILINECEK` olarak görünür.

### Sır taraması ve fikstür kaydı

Sır taraması, satırları dosya adına göre değil `tools/secret_fixtures.json`
içindeki **dosya + tam satır SHA-256** kayıtlarına göre muaf tutar. Her kayıt
`dosya`, `satir_sha256`, `gerekce` ve `kanit` taşır; `satir` alanı yalnız insan
denetimi içindir, eşleşme anahtarı değildir.

Tarama sırasında her satırın kendi SHA-256'sı hesaplanır. Yalnız aynı `dosya`
yolu ve aynı satır hash'i birlikte manifestte varsa satır sessiz kalır. Satır
metni değişirse hash tutmaz; değer başka bir dosyaya taşınırsa dosya yolu
tutmaz. İki durumda da bulgu üretilir; dosya, uzantı veya dizin adına göre toplu
muafiyet yoktur. Ayrıca `AKIAXXX` veya `AKIA1234567890` içeren satırlar desen
taramasından önce atlanır; bu, manifest kaydından bağımsız dar yer tutucu
kuralıdır.

Manifest yalnız bu araç deposundaki `tools/secret_fixtures.json` yolundan
okunur; `--lab` ile taranan ağacın kendi manifesti kullanılmaz. Kayıtların
`dosya` alanı `docs/OLCUM-02-CANLI-KOSU.md` ve
`KOMUT_TOOLKIT_v4/ARACLAR/betikler/v4_selftest.py` ile sınırlıdır; bu iki dosya
dışındaki kayıt, zorunlu alan eksikliği, geçersiz satır hash'i veya yinelenen
kayıt fail-closed hatadır. Manifest bozuk veya beklenen üst düzey biçimde değilse
tarama hata verir ve `--uygula` hiçbir şey yazmaz; manifest yoksa hiçbir kayıt
yoktur, dolayısıyla hiçbir satır muaf sayılmaz.

## İddia defteri ve kapsam sınırı

`make iddia`, bu depodaki public sayısal iddiaları `tools/iddia_defteri.json`
üzerinden yeniden ölçer; her `OLCULDU` satırının son ölçülen ham çıktı satırı
`tools/iddia_olcum.json` içinde aynı `IDD-*` anahtarıyla saklanır. Ham kanıt güncel
çıktıyla birebir aynı değilse veya beyanla çelişirse satır kırmızı olur; anlık
görüntü yalnızca `make iddia-yaz` ile yenilenir. Birebir kural korunur: satırın
tamamı saklanır ve tamamı karşılaştırılır. Tek dar istisna, doğası gereği her
commit'te değişen provenance parçasıdır (`commit=<sha>` · `tree=<sha>`); yalnız o
iki alan normalize edilir. `T1` kanıtı bu yüzden sayısal parça değil, tam
`OZ-TEST: … KANIT commit=… tree=…` satırıdır. Defter dört dokümanı tarar: kök
`README.md`, `README.tr.md`, bu dosya ve `docs/EN/QUICKSTART.md`. Tarihli kayıtlar (`OLCUM-*`, `SURUM.md`) ve üretilmiş
tablolar (`MUTASYON_KAPSAM.md`, `GUVENLIK.md`) kapsam dışıdır: bunlar yeniden
koşulacak iddia değil, ölçümün o günkü kaydıdır. Kapsam dışı dosyalar yeşil
sayılmaz; defterin `kapsam.haric` bloğunda gerekçeleriyle listelenir.

Kapsam kapısı bu sınırı makineye bağlar: public dokümanlardaki her sayısal jeton
varsayılan olarak iddiadır. Yalnız kimlik, sürüm, tarih/saat, çıkış kodu, saf
tablo hücresi, sıra/aralık ve komut seçeneği yapısal olarak muaftır; sözlükte
ölçüm adı bulunmayan sayısal ifadeler de kırmızıdır. Jeton defterdeki bir
alıntının içinde değilse `kapsam.sayisal_istisna` içindeki dar ve gerekçeli bir
istisnayla eşleşmek zorundadır. Eşleşmeyen jeton `dosya:satır` ve değeriyle,
gerekçesiz, ölü veya çok geniş istisna da kendi adıyla kırmızı olur. Kapsamın
kendisi böylece her koşuda denetlenir.

Defterin üst düzeyindeki `olcum_dosyasi` alanı ham kanıt dosyasını adlandırır
(`tools/iddia_olcum.json`); `make iddia` bu yolun tam olarak o dosya olduğunu
doğrular. Defterin durum dağılımı [`IDDIA-OZET.md`](IDDIA-OZET.md) içindeki
makine okunur özetle her koşuda karşılaştırılır; ayrışma `rc=2` ile kırmızıdır.
Tek bir satırın defter → komut → ham kanıt izi kök README'deki *Tek bir
iddiayı izlemek* bölümündedir.

`make iddia-hizli` yalnız hızlı satırları ölçer; `dogrula` ve `mutasyon`
komutlarını koşmaz. Atlanan satırlar `ATLANDI` olarak basılır ve PASS sayılmaz;
varsayılan `make iddia` tam koşu olarak değişmez. `--yaz --hizli` reddedilir,
çünkü kısmi anlık görüntü diğer satırların ham kanıtını silerdi.
