# ATLAS dış çalıştırma makbuzu

Bu makbuz dış makale ve teslimlerin **içeriksiz** çalıştırma kaydıdır. Makale
metni, ham girdi, PDF, DOCX veya araştırma verisi taşımaz. Yalnız kanıt
bağlarını taşır:

- commit ve tree,
- sürüm,
- girdi dosyalarının SHA-256 özeti ve bayt sayısı,
- kapı sonuçları (`rc`, hüküm ve kapı çıktısının SHA-256 özeti),
- `attestation.json` ve `manifest.sha256` dosyalarının SHA-256 digest'i.

Makbuz şeması:
[`../schemas/atlas-calistirma-makbuzu.schema.json`](../schemas/atlas-calistirma-makbuzu.schema.json).

## Üretim

Önce `make kanit` ile temiz bir doğrulama paketi üretin. Sonra dış girdileri
yalnız hash olarak ekleyin:

```bash
python3 tools/makbuz.py --calistirma \
  --paket kanit-paketi \
  --girdi makale=../dis/makale.md \
  --girdi ek=../dis/ek.md \
  --kullanim dis-makale \
  --cikti dis-makbuz.json
```

`--girdi` etiketleri küçük harfli ve kısa olmalıdır. Girdi dosyaları depo
dışında olmalıdır. Araç dosyayı parça parça okur; yalnız SHA-256 ve bayt
sayısını yazar. Makbuzun kendisi makale metnini içermez ve depoya eklenebilir.

`--kullanim` değeri `dis-makale` veya `dis-teslim` olabilir. Bütün kapılar
`PASS` değilse, paket manifesti bozuksa veya `SURUM.md` paketin sertifikalı
ağacıyla eşleşmiyorsa araç makbuz üretmez; hata kodu sıfırdan farklı olur.
Çıktı yolu girdi veya paket kanıtı dosyalarıyla çakışırsa yazma reddedilir.

## Doğrulama

Makbuz şemasını ve içeriksiz alanını denetlemek için:

```bash
python3 tools/makbuz.py --calistirma-dogrula dis-makbuz.json
```

Bu komut yalnız makbuzun biçimini denetler. Girdi dosyaları taşınmış veya
değişmişse, onların yeni SHA-256 değerleri makbuzdaki eski değerlerle
eşleşmez; makbuzu yeniden üretin.

## Sınır

Girdi hash'leri paketin kapıları üretildikten sonra makbuza eklenir. Bu
nedenle makbuz, dosyanın o çalıştırmada kullanıldığını tek başına kanıtlamaz;
yalnız dosya kimliğini ve boyutunu kayda bağlar. Girdinin kapılara verildiğini
iddia etmek için ayrıca teslim sözleşmesi gerekir.

Makbuz bir imza, zaman damgası veya yeniden üretilemezlik iddiası değildir.
Commit/tree, `attestation.json` ve `manifest.sha256` digest'leri aynı çalıştırma
paketindeki kanıtlarla bağ kurar. Dış teslimin kabulü için makbuzu teslim eden
tarafla birlikte doğrulayın.
