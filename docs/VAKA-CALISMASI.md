# ATLAS: “Tamam” beyanından kanıta

## Vaka çalışması — `DENEME/` hatasından bugünkü kapılara

**14 Aralık 2026 · ATLAS Research Lab**

> **Bir cümlede:** ATLAS bir makalenin doğru olduğunu kanıtlamaz. Bir teslimin
> hangi ölçülebilir kontrollerden geçtiğini ve nerede kanıtsız kaldığını gösterir.

ATLAS'ın ürünü daha iyi bir metin değil, **kanıt zinciridir**. Modelin “bitti”
demesi teslim sayılmaz; teslim, kendi dosyaları üzerinde koşan komutlarla
yargılanır.

## Kırılma: 8 düzeltme, 2 kanıt

23 Ağustos 2026'da `DENEME/` altında küçük bir makale koşusu yapıldı. Düzeltme
manifesti **8 FIX'in tamamını “UYGULANMIŞ”** ilan etti. İkinci model kapısı
**8/8 “UYGULANMIŞ_KANITLI”** dedi ve zincir **`FULL PASS v5.5.2`** verdi.

Ana metinde yalnız **FIX-001 ve FIX-002** vardı: 8 iddia, 2 kanıt. `FULL PASS`
yanlış pozitifti.

Koşu silinmedi; `DENEME/` bilerek dondurulmuş bir regresyon fikstürüdür. Bugün
`./demo` aynı klasörde hatayı gösterir: **REC-04** manifestin “uygulandı” dediği
**6/8** FIX'i metinde bulamaz; **REC-05** aynı 6 FIX'in “kanıtlı” sayıldığını
gösterir. Komut bilerek **rc=1** döner.

Ders tek cümle: **modelin sayı beyanı, metindeki kanıtın yerine geçmez.**

## Bugünkü kapılar ne ölçer?

“Kapı”, teslimin kendi baytları üzerinde koşan ve `PASS`/`FAIL` üreten bir
komuttur. **Fail-closed** şu demektir: ölçülemeyen sonuç `PASS` sayılmaz.

| Kapı | 14 Aralık 2026 kaydı | Ne ölçer? |
|---|---|---|
| `make dogrula` | **8/8** | Depo hijyeni, sözdizimi, sır taraması ve üç öz-test paketi |
| `make mutasyon` | **149 vaka**: 119 ateşleyen + 30 beklenen-bulgu | Kuralın ihlalde kırmızı hüküm ya da beklenen bulgu verdiğini |
| `make iddia` | **BAYAT — 7 satır** | Kamu belgelerindeki sayıları komut ve ham çıktıyla |
| `make yayin-kapisi` + `make kamu-lint` | **0 bulgu** | Public manifest, sır, kişisel yol, makale iskeleti |

`make dogrula` 8/8, “sekiz bağımsız doğru” demek değildir: sekiz kontrol ailesi
geçti demektir. İçinde ATLAS **146/146**, KOD **174/174** ve Toolkit **51/51**
testi vardır; sayılar `docs/DURUM.md`den gelir.

Mutasyon kataloğunda 122 kural vardır. **95** kural ateşleyen vakayla, **25**
kural yalnız beklenen-bulgu sözleşmesiyle test edilir; **2** kural gerekçeli
kapsam dışıdır. **`IDD-44` kapandı (14 Aralık 2026):** iddia yalnız `incelenmedi`/`onay`
ekseninde; aday sayısı ayrı `--sayim` kontrolünde. Her yeni belge artık
IDD-44'ü kırmaz.

## Ne kanıtlar, ne kanıtlamaz?

**Kanıtlar:**

- **Bilinen hatayı yakalar.** `DENEME/` 8 iddia ile 2 kanıt arasındaki farkı
  `REC-04` ve `REC-05` olarak gösterir; `./demo` rc=1 döner.
- **Yeşil yolu da ölçer.** `make temiz-teslim` 6/6 fikstürü geçer: sentetik
  temiz kök `rc=0`, beş kenar kök beklenen kırmızı/bozuk kodu verir.
- **Kuralın ateşlediğini görür.** Mutasyon bataryası 119 vakada kuralı
  gerçekten kırar; 30 vakada beklenen uyarıyı işaretler. “Kural yazıldı” ile
  “kural çalışıyor” aynı şey değildir.
- **Ağacı ve yayın sınırını bağlar.** `attestation.json` commit/ağaç/dosya
  hash'lerini; `make yayin-kapisi` public ağaca neyin girdiğini denetler.
  Depoda makale metni, PDF, korpus veya ham araştırma çıktısı yoktur.

**Kanıtlamaz:**

- **Akademik içerik doğruluğunu.** `REC-04` yalnız bir FIX kimliğinin metinde
  bulunup bulunmadığını ölçer; cümlenin bilimsel doğruluğunu, kaynağın
  gerçekliğini veya tezin özgünlüğünü ölçmez.
- **Dış hakemliği.** İki model kapısı insan hakemliği değildir; aynı
  sağlayıcıdan koşan çiftler sapma olarak kayda geçmiştir.
- **Tam kapsamı.** 122 kuralın 2'si kapsam dışıdır; 25 kural yalnız
  beklenen-bulguyla sınanır. Sayı defterinde de bir satır açıktır.
- **Her ortamı ve her projeyi.** Son yerel ölçüm macOS + Python 3.9'dur; CI
  Linux'ta koşar, Windows ölçülmemiştir. Bilinmeyen bir sır biçimi veya yeni
  bir hata sınıfı garanti edilmez.
- **Niyeti ve etiği.** Kapılar dosya ve kanıt zincirini denetler; yazarın etik
  kararını, etik kurul onayını veya dış denetçi görüşünü kanıtlamaz.

Kısaca: `PASS`, **“bu ağaç o anda bu kontrollerden geçti”** demektir.
**“Bu makale doğrudur”** demek değildir.

## Neden bu bir ürün?

ATLAS'ın ayırt edici yanı, hatayı saklamaması ve onu kalıcı bir teste
dönüştürmesidir. Yanlış `PASS` bir regresyon fikstürü olur; yeni bir kapı,
aynı hatanın bir daha sessiz geçmemesini sağlar.

```bash
./demo          # bilerek rc=1: 8 iddia, 2 kanıt
make dogrula    # 8/8
make mutasyon   # 149 vakalık kural kataloğu
make iddia      # giriş BAYAT — 7 satır
```

Bu sayfa 14 Aralık 2026'daki kamu ağacının anlık görüntüsüdür. Sayıların
kaynağı `docs/DURUM.md`, `docs/MUTASYON_KAPSAM.md` ve `tools/iddia_olcum.json`;
sınırların ayrıntısı `docs/IDDIA-OZET.md` ve `docs/YAYIN-SOZLESMESI.md`
içindedir. `IDD-44` PASS; `make iddia` BAYAT — 7 satır. Aday sayısı `make model-kimlik`
içindeki `--sayim` kontrolünde; IDD-44 ham kanıtı yalnız `incelenmedi`/`onay`.
Bir vaka çalışmasının değeri de açık kırmızıyı saklamamasıdır.
