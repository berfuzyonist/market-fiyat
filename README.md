# Market Fiyat

Kişisel kullanım için market fiyat karşılaştırma uygulaması: https://berfuzyonist.github.io/market-fiyat/

GitHub Actions beş marketin izin verilen herkese açık sayfalarını bağımsız işlerle kontrol eder. GitHub Pages katalogları ve fiyat geçmişini sunar. Bir marketin erişim hatası diğerlerinin çalışmasını engellemez.

## Ürün ajanları ve günlük arşiv

Zamanlamalar varsayılan dalda GitHub Actions açıkken çalışır. Saatler Türkiye saatidir. GitHub işleri geciktirebilir.

| Market | Zamanlama | Kapsam |
|---|---|---|
| Migros | 03.17 ve 14.17, ayrıca saatte bir | Katalog ve indirimler |
| Şok | 03.47 ve 15.47, ayrıca 30 dakikada bir | Katalog ve indirimler |
| BİM | 08.23 ve 16.23 | Aktüel ve indirimler |
| A101 | 04.11, 10.11, 16.11 ve 22.11 | Dönüşümlü ürün taraması |
| Tarım Kredi KOOP Market | 04.11, 10.11, 16.11 ve 22.11 | Dönüşümlü ürün taraması |

A101 ve Tarım Kredi işlerini GitHub Actions'ta **A101 ve Tarım Kredi ürün ajanları** üzerinden birlikte veya ayrı başlatabilirsin. Her ajan ana sayfayı, izin verilen site haritalarını ve tur başına en çok 60 bağlantıyı kontrol eder. Sınır `config.json` içindeki `pages` değeridir. Konum `data/status-<market>.json` içinde saklanır. İzin verilmeyen adres, engel veya okunamayan robots.txt taramayı durdurur. Yönlendirmeler izlenmez. Erişim ve yapılandırılmış fiyat bulunması garanti edilmez.

Bu iki ajan, JSON-LD Product içindeki açık TRY Offer fiyatlarını ürün kodu veya kalıcı bağlantı ile kaydeder. Tüm siteyi tek seferde taramaz. Fiyatı 10 gündür doğrulanmayan veya geçerlilik tarihi dolan ürünler karşılaştırmadan çıkar. Eski kayıtlar arşivde korunur. Son denemeyi ve kapsamı **Veri durumu** ekranında kontrol edebilirsin.

**Günlük ürün arşivi** her gece 23.31'de son yayımlanan kayıtları arşivler. GitHub Actions çalışmasının Artifacts bölümünde 60 gün saklanır. `manifest.json` zamanları, eksik kaynakları ve adetleri gösterir. Her marketin `.jsonl.gz` dosyasındaki satırlar katalog, kampanya veya bülten kaynağını belirtir. Arşive cihazdaki kişisel fiyatlar girmez. Arşiv zamanı, fiyatın son doğrulandığı zaman değildir. Aynı ürün birden fazla kaynakta bulunabilir.

Yerel arşiv oluşturmak için depo kökünde `python3 scripts/archive_products.py /tmp/market-arsiv` çalıştır. Ajanları yerelde `python3 collector/collect.py a101 rotation` ve `python3 collector/collect.py koop rotation` başlatır. Bunlar veri ve durum dosyalarını günceller. `publish-market-data.sh` yalnızca geçici Actions çalışma dizininde kullanılmalıdır.

Ana sayfa katalog ve fiyat dosyalarını uygulama yüklenirken istemeye başlar. Önceden hazırlanmış katalog tarayıcıda tekrar sıralanmaz. Fiyat geçmişi ürün ayrıntısı, fiyat alarmı, analiz veya fiyat düşüşü sekmesi için gerektiğinde yüklenir.

## A101, Tarım Kredi ve Şok

- **Fiyat ekle** ile rafta ya da afişte gördüğün ürünün adını, paket boyunu ve etiket fiyatını gir. Aynı ürünün sayfasından da ekleyebilirsin. İsim ve gramaj eşleşirse mevcut ürün grubuna katılır. Belirsiz eşleşme ayrı tutulur. Aynı markette son kayıt kullanılır.
- **Rafım** fiyatları tarayıcıda saklanır ve 48 saat sonra karşılaştırmadan çıkar. Ürün sayfasında **Düzenle** ile güncellenebilir veya silinebilir. Bu özellik için e-posta hesabı gerekmez.
- **Bülten** için yalnız bu işe ayrılmış Gmail hesabıyla marketlerin bültenlerine abone ol. GitHub Actions depo sırlarına `A101_MAIL_USER` ve `A101_MAIL_PASS` (uygulama şifresi) ekle. **E-posta afişleri** iş akışında önce `deneme` seçeneği ile bağlantıyı kontrol et. Normal çalışma günde beş defadır. Hesap bilgileri ön yüze yazılmaz.
- `scripts/mail_posters.py` Gmail’in DMARC doğrulamasını geçen bültendeki JSON-LD `Product` ve `Offer` kayıtlarından yalnız TRY cinsinde, bitiş tarihi belirtilmiş fiyatları alır. Son gün Türkiye saatine göre dahildir. Sadece görsel içeren afişlerden fiyat tahmin edilmez. Bültenler tam katalog sunmayabilir.
- Şok kategorilerinde HTML kartları okunamazsa aynı yanıtın Next.js ürün verisi kontrol edilir. Boş kategori taramayı eksik işaretler. 403 veya 429 alındığında durulur.

## Mimari

```
GitHub Actions (zamanlanmış)          GitHub Actions (talep)
 migros.yml / sok.yml / bim.yml        update-one-product.yml
        │ collector/collect.py                │ scripts/update_one_product.py
        │ scripts/publish-market-data.sh      │ (tek ürün isteği)
        ▼                                     ▼
   data/<market>.json, status-<market>.json, history-<market>.json, price-checks.json
        │  (main dalına commit → GitHub Pages)
        ▼
 index.html + js/match.js + js/core.js + js/app.js  (telefonda çalışan arayüz)
```

## Veri kaynakları

| Market | Katalog | İndirim | Tek ürün kontrolü |
|---|---|---|---|
| Migros | `rest/search/screens/<kategori>` (günde iki tam tarama) | Money indirimli + çoklu indirim listeleri (saatlik) | `rest/products/screens/<20000000000000+SKU>` (1 istek) |
| Şok | Kategori sayfaları (günde 2 tam tarama) | İndirimli ürünler + kampanyalar sayfası (30 dk) | Ürün sayfası (1 istek) |
| BİM | Yalnızca aktüel/indirim sayfaları (günde 2) | Aynı | Aktüel ürün sayfası (1 istek) |
| A101 ve Tarım Kredi | İzinli bağlantılar ve JSON-LD | Tarihli bültenler | Dönüşümlü tarama |

Kurallar: yalnızca `robots.txt` dosyasının izin verdiği adresler okunur (Migros ve Şok'ta `/arama` yasak, kullanılmaz); istekler arasında 3 sn beklenir; program kendini `User-Agent` ile açıkça tanıtır; 403/429 alınırsa market için durulur, yeniden denenmez; bot koruması aşılmaz.

Bilinen alan durumu: ad, fiyat, normal fiyat, stok, görsel, adres ve kampanya metni kaynaktan gelir. Kategori Migros/Şok'ta kaynaktan, BİM'de ürün adından tahmin edilir (`Diğer` oranı durum dosyasında raporlanır). BİM stok bilgisi yayımlamaz. Migros'ta indirimli fiyat yalnızca Money üyelerine geçerliyse `promo` alanına `Money kartlı fiyat` yazılır ve arayüzde "Money ile" etiketi gösterilir.

## Veri toplama akışı ve güvenlik ağları

1. `collect.py <market> <mod>` kaynaktan okur.
2. `validate_products` her kaydı denetler: kimlik/ad boş olamaz, kimlik market biçimine uymalı, fiyat sonlu ve > 0 olmalı; normal fiyat güncel fiyattan düşükse veya indirim %90'ı aşıyorsa indirim üretilmez; market dışı adres silinir. Geçersiz kayıt yayımlanmaz, eski hali kalır; sayılar `data_quality` alanında raporlanır.
3. Tam tarama yarıda kalırsa (403/429, ağ hatası) ya da şüpheli derecede az ürün dönerse katalog silinmez; **okunan ürünlerin fiyatları yine yayımlanır** (`partial: true`), okunamayanlar önceki doğrulamasıyla kalır ve arayüzde "eski veri" olarak işaretlenir. 10 gündür hiçbir taramada görülmeyen ürün katalogdan çıkarılır. Site haritasında kalmış ama kaldırılmış (404) Migros kategorileri atlanır; yalnızca keşif denemelerinin yarısından fazlası 404 ise tarama durur.
4. Dosyalar geçici dosyaya yazılır, JSON olarak doğrulanır, `os.replace` ile atomik olarak değiştirilir. Boş katalog asla yazılmaz.
5. `publish-market-data.sh` her denemede en güncel `main` üzerine yeniden kurar (rebase yok), yalnızca daha yeni ve başarılı (ya da kısmi) veriyi yayımlar; başarısız denemeler yalnızca durum kaydını günceller.
6. Yayımlarken katalog `scripts/datamerge.py` ile **ürün bazında** birleştirilir: aynı ürün için son doğrulama zamanı (`seen`) daha yeni olan satır kalır. Böylece 2 saat süren Migros taraması, bu sürede saatlik indirim taramasının veya "Fiyatı Güncelle"nin yazdığı daha yeni fiyatı ezmez. Eksiksiz tam taramada katalogda olmayan ürün, tarama başladıktan sonra doğrulanmamışsa düşer.

## İş akışları

| Dosya | Tetikleyici | Not |
|---|---|---|
| `migros.yml` | günde 2 tam (TR 03:17 ve 14:17), saatlik indirim | tam ve indirim concurrency grupları ayrı |
| `sok.yml` | günde 2 tam, 30 dk'da bir indirim | |
| `bim.yml` | günde 2 aktüel | |
| `update-one-product.yml` | `[FİYAT GÜNCELLE]` başlıklı talep (issue) | yalnızca OWNER/MEMBER/COLLABORATOR; sıralı; 10 dk zaman aşımı |
| `tests.yml` | PR ve main dışı itmeler | Python + JavaScript testleri, JSON doğrulama |
| `public-markets.yml` | günde 4 | A101 ve Tarım Kredi için ayrı işler |
| `archive.yml` | günde 1 | Ürün arşivi |
| `a101-mail.yml` | günde 5 | A101 ve Tarım Kredi bültenleri |
| `posters.yml` | günde 5 (TR 08:43–20:43) | BİM "Afişler" sayfası ve Şok kampanyalar sayfası (her biri tek istek) → `data/posters-<market>.json`. Görseller indirilmez, marketin kendi adresleri listelenir. Migros için ana sayfadaki kampanya görselleri (`/rest/banners/main-page-slider` ve `main-page-under-slider`) ve her görselin bağlandığı ürün listesi (`/rest/search/screens/<ad>-l-<hex>`, kampanya başına en çok 10 sayfa) okunur; `data/posters-migros.json` kapakları ve kampanya ürünlerini ana veriyle aynı sıkıştırılmış biçimde tutar. Arayüzde her kampanyanın orijinal kapağıyla kendi sayfası vardır (`#afis/<liste>`; Şok kampanyalarında ürünler kampanyanın `skuIds` alanından, BİM afişlerinde aynı tarihli aktüel ürünlerden gelir); listedeki ürün katalogda yoksa eklenir, liste daha yeni okunduysa fiyatı güncellenir. A101 ve Tarım Kredi ayrı bülten iş akışını kullanır. |
| `health.yml` | 3 saatte bir | `scripts/health.py`: veri yaşı (Migros/Şok 6 sa, BİM 30 sa, A101/Tarım Kredi 18 sa) ve son 48 saatte doğrulanan ürün oranı; sorun varsa `[SAĞLIK]` talebi açar/günceller, düzelince kapatır. Depoya yazmaz. |

GitHub Actions zamanlaması en iyi çaba esaslıdır; dakikası garanti değildir.

## Fiyat güncel mi? (herkes için, kayıt yapmaz)

Her ürünün ayrıntısında **Fiyat güncel mi?** düğmesi vardır. GitHub hesabı gerektirmez, hiçbir veri yazmaz. Market siteleri başka sitelerden tarayıcı isteğine izin vermediği (CORS başlığı yok) ve proje harici sunucu kullanmadığı için uygulama canlı fiyatı kendisi okuyamaz; karar, fiyatın marketin sitesinden en son ne zaman doğrulandığına (`seen`) ve marketin son tarama sonucuna göre verilir:

- 6 saatten yeni: **Güncel**
- 6–30 saat: **Büyük olasılıkla güncel**
- 30 saatten eski veya bilinmiyor: **Eski olabilir**
- BİM tarihi gelmemiş/geçmiş ürün: **Henüz satışta değil / Satış dönemi geçmiş**

Son otomatik tarama başarısızsa bu ayrıca söylenir. Panelde marketin ürün sayfasına canlı fiyatı görmek için bağlantı bulunur.

## Fiyatı Güncelle (depo sahibi için, tek ürün kontrolü)

GitHub hesabı ve depoda yetki gerektirir; sonucu veriye kaydeder. Arayüzde "Fiyat güncel mi?" panelinin altında ikincil bağlantı olarak durur.


1. Uygulamada ürün kartındaki veya ürün ayrıntısındaki **Fiyatı Güncelle** GitHub'da hazır doldurulmuş bir talep sayfası açar; **Create** ile gönderilir. Talep gövdesinde gizli işaret vardır: `{"market","id","name"}`.
2. İş akışı işareti doğrular (market, kimlik biçimi, ürünün katalogda olması, adın kayıtla aynı olması). Elle değiştirilmiş/sahte talepler markete istek atılmadan reddedilir. Kullanıcı metni kabuğa gömülmez, yalnızca ortam değişkeniyle Python'a aktarılır.
3. Ürün **tek istekle** kaynaktan okunur (robots.txt + ürün). Bütün katalog taranmaz. Aynı ürün 10 dakika içinde yeniden sorgulanmaz.
4. Kaynaktaki ad kayıtla örtüşmüyorsa, fiyat geçersizse, ürün 404 ise veya site hata verirse **"Ürün doğrulanamadı"** yazılır; eski fiyat korunur.
5. Sonuç en güncel `main` üzerine uygulanır (8 denemeye kadar): yalnızca o ürünün satırı (`price`, `regular`, `in_stock`, `seen`), `data/price-checks.json` ve fiyat geçmişi güncellenir. Katalogun `updated` zamanı değiştirilmez; böylece saatlik taramaların yayımlanması engellenmez. Arayüz, daha yeni olan kontrol sonucunu katalogdaki satırın üzerine uygular.
6. Talebe ürün adı, market, önceki/yeni fiyat, değişim tutarı ve yüzdesi, stok, kontrol zamanı ve sonuç yorum olarak yazılır, talep kapatılır.

## Fiyat geçmişi

`data/history-<market>.json`: `items[id] = [[unix_saniye, fiyat, normal_fiyat, kaynak], ...]`. Yalnızca gerçek değişimler yazılır (aynı fiyat tekrar eklenmez). Kaynak: `full`, `deals`, `aktuel`, `manual`, ilk noktada `önceki`. Ürün başına en fazla 12 nokta, 180 günden eski noktalar silinir. Geçmiş, yayımlanan iki sürüm karşılaştırılarak `publish-market-data.sh` içinde çıkarılır; yazılamazsa fiyat yayımlanması engellenmez.

## JSON biçimi

`data/<market>.json`:

```json
{"updated":"ISO 8601 UTC","market":"sok","prefix":{"sok":{"image":"…","url":"…"}},"cats":{"sok":["…"]},
 "fields":["id","name","price","regular","in_stock","image","url","cat","promo","seen"],
 "products":[["sok:10","Crown Cola Pet 250 ml",14.0,14.0,1,"<görsel eki>","<adres eki>",20,"",1795242028]]}
```

`seen` (Unix saniye) ürünün kaynaktan en son doğrulandığı andır; 48 saatten eski doğrulamada arayüz indirim göstermez ve "eski veri" uyarısı verir. Eski 9 sütunlu dosyalar hem Python hem JavaScript tarafından okunur (`seen` yoksa dosyanın `updated` zamanı kullanılır).

`data/status-<market>.json`: `started_at`, `finished_at`/`checked_at` (son deneme), `last_successful_data_at`/`data_updated` (son başarılı veri), `status`, `complete`, `collected_products` (bu denemede okunan), `total_products` (yayımlanan katalog), `discounted_products`, `invalid_products`, `data_quality`, `duration_seconds`, `errors`, `quality_warnings`, `run_id`, `last_attempt_by_mode`. Başarısız deneme son başarılı veri zamanını silmez.

`data/price-checks.json`: `{"v":1,"checks":{id:{status:"updated|unchanged|failed",checked_at,old_price,new_price,change,change_pct,in_stock,message,issue}}}` (en fazla 1500 kayıt).

## Arayüz kuralları

- BİM aktüel tarihi henüz gelmediyse ürün "Yakında" gösterilir, listede en ucuz seçilmez; süresi biten indirim dönemleri ve 21 günden eski aktüeller indirim/kampanya listelerine girmez.
- Normal fiyat güncel değilse (eski doğrulama) indirim yüzdesi üretilmez.
- Arama 150 ms gecikmeyle çalışır; görseller tembel yüklenir, bozuk görsel gizlenir.

## Yerel geliştirme ve testler

```bash
python3 -m unittest discover -s tests -v      # toplayıcı, tek ürün kontrolü, geçmiş (ağ taklit edilir)
node --test tests/js/*.test.js                # js/core.js
python3 -m http.server 8000                   # arayüz: http://localhost:8000
python3 collector/collect.py sok deals        # gerçek kaynaktan okur, data/ altına yazar
```

Hata ayıklama: Actions çalıştırma kaydında toplayıcı durum JSON'unu yazdırır; ayrıca `data/status-<market>.json` içindeki `status`, `notes`, `quality_warnings` ve `last_attempt_by_mode` alanlarına bakın.

## Gizli bilgiler ve güvenlik

Hiçbir API anahtarı veya parola kullanılmaz; iş akışları yalnızca GitHub'ın verdiği `GITHUB_TOKEN` ile çalışır (`contents: write`, talep işinde `issues: write`, test işinde `contents: read`). Talep içeriği kabuk komutuna dönüştürülmez. Arayüz tüm metinleri HTML'e kaçışla yazar.

## Bilinen kısıtlamalar

- Fiyatlar marketlerin online fiyatıdır; şube rafındaki fiyat ve stok farklı olabilir. Migros fiyatı varsayılan mağaza için döner; bölge seçimi yapılmaz.
- BİM yalnızca aktüel ürünleri yayımlar; stok bilgisi yoktur.
- Şok ürün sayfası yaklaşık 0,5 MB'tır; tek ürün kontrolü yine de tek istektir.
- Tek ürün kontrolü GitHub hesabıyla talep açmayı gerektirir (uygulamada anahtar saklanmaz).
- Migros tam taraması ~1,5-2 saat sürer ve zaman zaman 403 (erişim sınırı) ile durur; bu durumda eski veri korunur.

## Kullanım kolaylıkları

- **Arama alakası** (`MFC.searchScore`): Türkçe karaktersiz eşleşir ("sut" → "süt"); kelimenin adda tek başına
  ya da sonda (asıl ürün) geçmesi öne, türevleri ("Yumurtalı", "Püresi", "Süzgeci") geriye alınır; en alakalı
  sonuçların çoğunun bulunduğu bölüm (yumurta → kahvaltılık) öne çıkar.
- **Liste**: serbest notlar ("ekmek"), WhatsApp/SMS ile metin olarak paylaşma, aynı tür ve benzer boyda birim
  fiyatı en az %5 ucuz muadil önerisi (tek dokunuşla değiştirme). Ürün sayfasında da en çok 3 muadil gösterilir.
- **Çevrimdışı** (`sw.js`): her istek önce internetten yapılır; bağlantı yoksa son kaydedilen sürüm açılır.
- **Fiyat tarihçesi** (`scripts/pricehist.py`, v2): her yayımda fiyat, etiket fiyatı ve kampanya metni önceki
  sürümle karşılaştırılır; değişiklik varsa `data/history-<market>.json`'a nokta eklenir (ürün başına 40 nokta,
  180 gün; `since` takibin başladığı an). Ürün sayfasında marketler ayrı renkte basamaklı grafik, en düşük/en
  yüksek, "kayıtlı en düşük fiyat" rozeti, son indirim/kampanya/zam tarihi ve değişim listesi (`MFC.histInfo`).
- **PDF aktarma**: Listem → "PDF aktar" görselli, market market tablo hazırlar; tarayıcının yazdırma ekranında
  "PDF olarak kaydet" ile dosya olur (sunucu ya da dış servis kullanılmaz).

## Site derleme

Tarayıcıda çalışan Tailwind ve tüm Lucide kütüphanesi yerine derlenmiş dosyalar kullanılır:
`npm ci && npm run build` → `css/tw.css` (Tailwind 3, yalnızca kullanılan sınıflar), `js/icons.js`
(kodda adı geçen ikonlar) ve `index.html`'deki `?v=<içerik özeti>` sürüm etiketleri. `tests.yml`
derlemenin güncel olduğunu denetler. Yazı tipleri (Rubik, Nunito Sans; SIL Open Font License)
`fonts/` altında, yalnızca latin ve latin-ext alt kümeleriyle sitede barındırılır. `sw.js` sürüm
etiketli dosyaları ve yazı tiplerini önbellekten, sayfa ve veriyi önce internetten verir.

## Akıllı sepet

`js/basket.js` (`MFB.optimize`): listedeki her ürün için marketlerdeki tutar (adet şartı sağlanan
kampanya dahil, sepet tutarı şartlı kampanyalar hariç) kuruş cinsinden tam sayıyla hesaplanır.
Planlar: her ürün en ucuz markette (çoklu), tek market (eksik ürün sayısıyla), en fazla 2 market.
Kullanıcının ürün bazında seçtiği market korunur; eski (48 saat+) ve Money kartlı fiyatlar uyarılır.
Seçili plan liste gruplamasına, paylaşım metnine ve PDF'e uygulanır. Kayıtlı sepetler cihazda
(`localStorage`, en çok 20) tutulur.

## Fiyat analizi

`js/insights.js` (`MFI`): kayıtlı fiyat geçmişinden 7/30 günlük değişim (o tarihteki fiyat kayıtlı değilse
hesaplanmaz), son değişim, 30 günün en düşüğü, gerçek indirim (marketin ilan ettiği indirim ile indirimden
hemen önceki kayıtlı fiyata göre gözlenen düşüş) ve temel sepet endeksi (her markette bulunan temel ürünler,
en düşük birim fiyat × standart miktar; resmi enflasyon verisi değildir). Analiz sayfası `#analiz`; takip 7
günü doldurana kadar değişimler takip başlangıcına göre gösterilir.

## Şikâyet ve kaldırma talepleri

Yasal uyarı, kullanım koşulları ve gizlilik metni `yasal.html`'dedir. Uygulama ilk açılışta özetini gösterir ve onay ister (`LEGAL_V`; metin önemli ölçüde değişirse bu sayı artırılır, herkesten yeniden onay istenir). İletişim adresi: supermarketfiyatlari@gmail.com.

Bir market veya hak sahibi şikâyet ederse hemen yapılacaklar:

1. `config.json` → `"paused_markets": ["migros"]` (ilgili market anahtarı: `migros`, `sok`, `bim`, `a101`, `koop`).
   Bundan sonra o markete hiçbir istek gitmez. Toplayıcılar, afiş çekme, e-posta afişleri ve "Fiyatı Güncelle" durur, yayımlama adımı atlanır.
   Bir sonraki yayımda o marketin ürünleri ve afişleri uygulamadan kalkar (istemci verisi ve `index.json` → `paused`).
2. Tamamen silme istenirse `data/<market>.json`, `data/status-<market>.json`, `data/history-<market>.json`, `data/posters-<market>.json` ve `data/client/<market>-*.json` dosyaları kaldırılır.
3. Talebe yanıt verilir. Yasal metinde en geç 3 iş günü öngörülmüştür.
