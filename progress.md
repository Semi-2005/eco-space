# İlerleme

Projenin görev dağılımı ve ilerlemesi burada tutulur; tek doğru kaynak bu dosyadır. Claude oturumları bu dosyayı `CLAUDE.md` içindeki "İlerleme takibi" kurallarına göre okur ve günceller.

- **Saat 0 (hackathon başlangıcı):** _(doldurun, örn. 2027-01-10 10:00)_
- **Aktif blok:** Saat 34–42 · Sağlamlaştırma

İşaretler: `[ ]` yapılacak · `[x]` bitti · satır sonunda `— sürüyor (Kişi N): …` üzerinde çalışılıyor.

## Ekip

| Kişi | Alan | Klasörler | Git kullanıcı adı |
|---|---|---|---|
| Kişi 1 | Görüntü işleme, Telegram botu | `vision/`, `backend/app/services/telegram_bot.py` | YigithanErken16 |
| Kişi 2 | Backend ve IoT | `backend/`, `simulator/`, `docker-compose.yml` | Semi |
| Kişi 3 | Arayüz ve sunum | `frontend/`, `site/`, `README.md`, `docs/` | Emir Ozer |

## Kapılar

Bir kapı yalnızca üç kişi zinciri birlikte denedikten sonra "Geçti" olur.

| Saat | Kapı kriteri | Durum |
|---|---|---|
| 2 | Herkes kendi servisini çalıştırıyor, sözleşmeler `docs/contracts.md` içinde ve onaylı | Geçti |
| 8 | Telefonun önünden çekilince simüle ışık kapanıyor ve dashboard'da görünüyor | Geçti |
| 20 | Panelden değiştirilen bir eşik yeniden başlatmadan karara yansıyor, karar motoru testleri geçiyor | Geçti |
| 34 | Ön soğutma hava tahminine göre hesaplanıyor; IoT'siz sınıf için Telegram görevi gelip "Yapıldı" ile kapanıyor | Geçti |
| 42 | Kod donar; bundan sonra yalnızca hata düzeltilir | Bekliyor |
| 48 | Demo senaryosu üç kez sorunsuz oynatıldı, yedek video hazır | Bekliyor |

## Engeller

Kimi beklediğini yaz; çözülünce satırı sil.

- _(yok)_

## Görevler

### Saat 0–2 · Kurulum ve sözleşmeler

**Ortak**

- [x] O-01 · Arayüz sözleşmelerini yaz ve üç kişi onaylasın — bitti 2026-12-19 04:05
- [x] O-02 · Demo sınıflarını seç: dört sınıf, biri IoT'siz

**Kişi 1**

- [x] K1-01 · YOLO nano'yu RTX 4060'ta CUDA ile çalıştır, örnek bir karede kişi say — bitti 2026-12-19 04:11

**Kişi 2**

- [x] K2-01 · FastAPI iskeleti, `.env` okuma, SQLite modelleri — bitti 2026-12-19 04:18
- [x] K2-02 · Mosquitto'yu `docker-compose` ile çalıştır — bitti 2026-12-19 04:35

**Kişi 3**

- [x] K3-01 · Vite + React + TypeScript iskeleti ve boş sayfa kabukları — bitti 2026-12-19 04:24

### Saat 2–8 · Yürüyen iskelet

**Kişi 1**

- [x] K1-02 · `detector.py` ve `main.py`: `POST /frame` sayıyı döndürsün ve backend'e iletsin — bitti 2026-12-19 04:49
- [x] K1-03 · Kareler yalnızca bellekte işlensin, diske hiçbir şey yazılmasın — bitti 2026-12-19 04:49
- [x] K1-04 · Cloudflare Tunnel: telefon kamera sayfasını HTTPS ile açabilsin — bitti 2026-12-19 05:30

**Kişi 2**

- [x] K2-03 · `POST /api/occupancy` ve `GET /api/rooms` — bitti 2026-12-19 05:02
- [x] K2-04 · `sim.py`: sanal ışık ve klima `set` komutunu dinlesin, `state` yayınlasın — bitti 2026-12-19 05:02
- [x] K2-05 · İlk kural: sınıf N dakika boşsa ışığı kapat; `seed.py` ile demo sınıfları — bitti 2026-12-19 05:02

**Kişi 3**

- [x] K3-02 · Kamera sayfası: telefon kamerasından belirli aralıkla kare gönder — bitti 2026-12-19 05:11
- [x] K3-03 · Dashboard: sınıf kartları, kişi sayısı, simüle cihazların durumu — bitti 2026-12-19 05:11

### Saat 8–20 · Çekirdek kurallar ve yönetim

**Kişi 1**

- [x] K1-05 · `smoothing.py`: medyan penceresiyle yumuşatma — bitti 2026-12-19 06:26
- [x] K1-06 · `eval/`: 20–30 karede elle sayım ile model sayımını karşılaştır, hata payını not et — bitti 2026-12-19 06:56
- [x] K1-07 · Telegram botu: görevliye görev ve "Yapıldı" butonu — bitti 2026-12-19 07:52
- [x] K1-13 · Panelde her sınıf için ışık aç/kapat tuşu: `POST /api/rooms/{id}/light` (yeni) — bitti 2026-12-19 06:14

**Kişi 2**

- [x] K2-06 · `decision.py`: ışık ve klima için ayrı bekleme süreleri, saf fonksiyon olarak — bitti 2026-12-19 07:11
- [x] K2-07 · `tiers.py`: doluluk yüzdesinden klima kademesi ve hedef sıcaklık — bitti 2026-12-19 07:11
- [x] K2-08 · Ayarlar ve ders programı API'si; tüm eşikler veritabanında — bitti 2026-12-19 07:11
- [x] K2-09 · IoT olmayan sınıflar için `tasks` API'si — bitti 2026-12-19 07:11
- [x] K2-10 · Karar motoru için birim testleri — bitti 2026-12-19 07:11

**Kişi 3**

- [x] K3-04 · Yönetici paneli: bekleme süreleri ve doluluk kademeleri — bitti 2026-12-19 07:31
- [x] K3-05 · Yönetici paneli: sınıflar, cihazlar, ders programı — bitti 2026-12-19 07:31
- [x] K3-06 · Basit yönetici girişi (tek şifre, `.env` içinden) — bitti 2026-12-19 07:31

### Saat 20–34 · Akıllı özellikler

**Kişi 1**

- [x] K1-08 · Telegram: yöneticiye uyarı, öğrenciye boş sınıf sorgusu — bitti 2026-12-19 08:53
- [x] K1-09 · Kare gelmezse sayı "bilinmiyor" olsun ve buna göre kapatma kararı verilmesin — bitti 2026-12-19 08:09
- [x] K1-10 · Gizlilik kontrolü: hiçbir karenin diske yazılmadığını doğrula — bitti 2026-12-19 08:09

**Kişi 2**

- [x] K2-11 · `weather.py`: Open-Meteo saatlik tahmini, önbellekli — bitti 2026-12-19 08:23
- [x] K2-12 · `precool.py`: temel süre + sıcaklığa göre ek + doluluğa orantılı ek, üst sınırlı, sınav çarpanıyla — bitti 2026-12-19 08:23
- [x] K2-13 · `energy.py`: önlenen açık kalma süresi × cihaz gücü → kWh, TL, CO₂ — bitti 2026-12-19 08:23

**Kişi 3**

- [x] K3-07 · Boş sınıf bulucu: şu an boş ve yakında dersi olmayan sınıflar — bitti 2026-12-19 08:38
- [x] K3-08 · Enerji paneli: kWh, TL, CO₂ ve kullanılan varsayımlar açıkça — bitti 2026-12-19 08:38
- [x] K3-09 · Yönetici paneli: ön soğutma parametreleri, sınav takvimi, enerji varsayımları — bitti 2026-12-19 08:38

### Saat 34–42 · Sağlamlaştırma

**Kişi 1**

- [x] K1-11 · Demo akışını telefondan, tünel üzerinden baştan sona dene — bitti 2026-12-19 12:28
- [x] K1-14 · Haftalık Telegram raporu: kWh, TL, en çok boş kalan sınıflar (yeni) — bitti 2026-12-19 13:46
- [x] K1-15 · Ana ekranda aylık kazanç göstergesi ve arayüzün ortak renk şablonu (yeni) — bitti 2026-12-19 14:01
- [x] K1-16 · İngilizce arayüz seçeneği (yeni) — bitti 2026-12-19 14:52
- [x] K1-17 · Koyu tema seçeneği (yeni) — bitti 2026-12-19 14:17
- [x] K1-18 · Genel arayüz iyileştirmeleri (yeni) — bitti 2026-12-19 14:41
- [x] K1-19 · Sınıf kartlarında ısıtma, soğutma ve ışık efektleri (yeni) — bitti 2026-12-19 14:22
- [x] K1-20 · Köşede hava durumu, tarih ve saat göstergesi (yeni) — bitti 2026-12-19 14:35
- [x] K1-21 · Okul ve ofis geçişi: tek ayarla bütün metinler değişir (yeni) — bitti 2026-12-19 16:27
- [x] K1-22 · Ofise geçince ders adları toplantı, sınıf kodları oda adı olur; okula dönünce geri gelir (yeni) — bitti 2026-12-19 17:02
- [x] K1-23 · Yeni arayüzle uçtan uca deneme ve bulunan hatanın düzeltilmesi (yeni) — bitti 2026-12-19 17:36
- [x] K1-24 · Sahnedeki demoyu 1,5 dakikaya indir, kalan özelliklerin slayt ve sitedeki yerini belirle (yeni) — bitti 2026-12-19 18:06
- [x] K1-25 · Demoyu çift tıklayarak açan başlatıcı (yeni) — bitti 2026-12-19 19:19
- [x] K1-26 · Cihazı olmayan yeni sınıfta "bilgisi yok" yerine "henüz bağlanmadı" yazısı (yeni) — bitti 2026-12-20 13:10
- [x] K1-12 · Sunumun görüntü işleme ve gizlilik bölümü — bitti 2026-12-19 10:02

**Kişi 2**

- [x] K2-14 · Anlamlı bir günlük demo verisi ve onu tek komutla sıfırlayan betik — bitti 2026-12-19 09:45
- [x] K2-15 · MQTT ve hava durumu bağlantısı koparsa yeniden bağlanma — bitti 2026-12-19 09:45
- [x] K2-16 · Sunumun karar motoru ve enerji hesabı bölümü — bitti 2026-12-19 10:17

**Kişi 3**

- [x] K3-10 · Arayüz cilası ve Türkçe metinlerin gözden geçirilmesi — bitti 2026-12-19 09:57
- [x] K3-11 · README: kurulum, mimari, gizlilik, ölçeklenebilirlik — bitti 2026-12-19 09:57
- [x] K3-12 · Sunum slaytları ve demo akışı — bitti 2026-12-19 10:28

### Saat 42–48 · Demo hazırlığı

**Ortak**

- [ ] O-03 · Demo senaryosunu üç kez prova et
- [ ] O-04 · Yedek ekran kaydını al (Kişi 3)
- [ ] O-05 · Sunum provası: her kişi kendi bölümünü anlatır

### Zaman kalırsa

Öncelik sırasıyla; yalnızca o kişinin olmazsa olmaz görevleri bittiyse başlar.

- [ ] Z-01 · YOLO ince ayarı (Kişi 1): etiketli veri 20. saate kadar hazırsa eğit; `eval/` sonucu daha iyiyse yeni ağırlığa geç
- [ ] Z-02 · Sınav modu için görevliye sabah görev listesi (Kişi 2)
- [ ] Z-03 · Sınıf detayında doluluk geçmişi grafiği (Kişi 3)
- [ ] Z-04 · Tek sayfalık tanıtım sitesi, README içeriğinden (Kişi 3) — sürüyor (Kişi 3): kalan: yayın

## Kayıt

Her kişi yalnızca kendi bölümüne, en yeni en üstte olacak şekilde yazar: `YYYY-MM-DD HH:MM · görev kimliği · ne oldu`.

### Kişi 1

- 2026-12-20 13:10 · K1-26 · Panelden eklenen sınıfın durum bildiren cihazı yoksa kartta "Işık henüz bağlanmadı" ve "Klima henüz bağlanmadı", Cihazlar sayfasında "Bağlanmadı" yazıyor (İngilizcesi de). Yalnızca metin değişti; B206 ile panelde bakıldı
- 2026-12-19 19:40 · K1-25 · Bilgisayar yeniden başlatıldıktan sonra başlatıcı çalıştı, `b` ile demo başa alındı. Windows disk belleği devrede, boş pay 18,7 GB (önce 2,4–6,7). Son açılışın kaydında telefondan kare yok
- 2026-12-19 19:19 · K1-25 · `demo-baslat.cmd` (`demo_baslat.py`): Docker'ı, bütün servisleri ve tüneli açar, demoyu başa alır, çökeni yeniden başlatır, pencere kapanınca hepsini kapatır; `b` başa al, `y` telefonsuz yedek. Denendi: Docker kapalıyken açılış, sayım ve backend'i öldürme, telefonsuz yedek (ışık 17, klima 32, görev 36 sn), pencereyi kapatma. Panel 50 sn'de hazır; Cloudflare adresi 1–3 dakikada açılıyor, QR o zaman gösteriliyor. Bilgisayar yeniden başlatıldıktan sonra ve gerçek telefonla denenmedi
- 2026-12-19 18:42 · K1-24 · Yeni sürelerle gerçek telefon, tünel ve Telegram'la ikinci deneme: B204 sıfıra indikten sonra ışık 16, klima 30, görev Telegram'da 37 sn; "Yapıldı" 3 sn sonra. Sayım başından görevin kapanmasına 52 sn, kare hatası yok
- 2026-12-19 18:29 · K1-24 · Görevli görevi klimadan 5–6 sn sonra geliyor (önce 15 sn'ydi): demo beklemeleri 15/30/35 sn, demo bilgisayarının `.env` dosyasında `DECISION_INTERVAL_SEC=1`. Ayrı kopyada dört kez ölçüldü
- 2026-12-19 18:24 · K1-24 · Kısa akış gerçek telefon, tünel ve Telegram'la denendi: B204 sıfıra indikten sonra ışık 17, klima 32, C302 görevi 47 sn'de geldi, "Yapıldı" 5 sn sonra kapattı; 39 karenin hepsi ulaştı. Görev Telegram'a 1 sn içinde gitti, beklenen süre bizim 45 sn ayarımız
- 2026-12-19 18:06 · K1-24 · Canlı demo tek hikâye: sayım, ışık ve klimanın kapanması, görevli görevi, Ofis'e geçiş. Tek komut `python -m app.demo --sahne`; B204 boşalınca C302 de boşalıyor. Demo beklemeleri 15/30/45 sn oldu. Ayrı kopyada ölçüldü: ışık 21, klima 36, görev 51 sn. Slayt ve site dağılımı `docs/demo-akisi.md` içinde. **Emir'e:** bir yeni slayt (Telegram, üç ekran görüntüsü), yeni tasarımla ekran görüntüleri, kapanışa QR; site (Z-04) sırası aynı belgede. **Dikkat:** demo bilgisayarında Windows disk belleği kapalı; bellek tükenince sayım servisi yanıt vermedi, sunumdan önce açılmalı. Gerçek telefon ve Telegram'la denenmedi
- 2026-12-19 17:36 · K1-23 · Ayrı bir kopyada (kendi veritabanı, MQTT'si ve cihazları) denendi: fotoğraftan sayım (0–3 kişi), ışık 34 sn, klima 1 dk, IoT'siz odaya görev, ön soğutma, iptal, kamera kesilince bilinmiyor, rapor; 17 adres okul/ofis, Türkçe/İngilizce, açık/koyu ve telefon–bilgisayar genişliklerinden 10 karışımda tarandı; yönetim formları ve MQTT/sunucu kesintisi denendi. **Düzeltilen hata:** sunucuya ulaşılamazken yönetim sayfası geçerli oturumda da giriş ekranına atıyordu. Backend 279, vision 20, simülatör 13 test geçiyor. Denenmeyen: gerçek telefon kamerası, tünel ve Telegram
- 2026-12-19 17:02 · K1-22 · Ofis seçilince veritabanındaki adlar da değişiyor: A101 Büyük Salon, B204 Toplantı Salonu, B205 Sunum Odası, C302 Eğitim Odası; Veri Yapıları → Proje Toplantısı gibi (`app/services/venue_names.py`). Okula dönünce eskisi geliyor. Kodlar (B204) QR, MQTT ve API'de aynı. Panelde artık kod yerine ad (`room.name`) gösterilmeli; `GET /api/precool` yanıtına `room_name` eklendi, görev metni de adla başlıyor. Listede olmayan ders adına ve elle verilen sınıf adına dokunulmuyor. Backend'de 279 test geçiyor, geçiş panelde iki yönde denendi. Gerçek Telegram'da denenmedi
- 2026-12-19 16:27 · K1-21 · Yönetim → Kurallar'da "Kullanım yeri: Okul / Ofis". Ofiste sınıf → oda, ders → toplantı, sınav → önemli toplantı; panel (Türkçe ve İngilizce), Telegram botu, rapor ve ayar açıklamaları birlikte değişiyor, açık paneller 10 sn içinde kendiliğinden geçiyor. Karar motoru, API alanları, adresler ve veriler aynı. **Okula özgü yeni metin ekleyen** ofis hâlini de yazmalı: panelde `t('Sınıf', 'Room', 'Oda')`, sunucuda `say("sınıf", "oda")` (`app/services/wording.py`). Ofis demosu: `python -m app.demo --ofis`. Backend'de 275 test geçiyor; ofis modunda bütün sayfalar iki dilde tarandı. Gerçek Telegram'da ofis metinleri denenmedi
- 2026-12-19 16:08 · K1-18 · Açılış ekranı (`Splash.tsx`): logodaki sınıfın lambası yanıyor, ad ve slogan beliriyor, 3 sn sonra panel açılıyor. Sekme başına bir kez, tıklayınca geçiliyor, kamera sayfasında yok. Yönetici girişi ortalandı
- 2026-12-19 16:06 · K1-18 · Yönetim bölümü sadeleşti, bilgiler aynı: menü solda gruplu, ayarlar satır satır (`SettingsForm.tsx`), kaydetme çubuğu yalnızca değişiklik olunca çıkıyor (`SaveBar.tsx`), sınıflar "Düzenle" ile açılan liste, ders programı gün gün ve satır işlemleri "⋯" menüsünde (`RowMenu.tsx`), ön soğutma planı kart. Doluluk kademeleri bekleme sürelerinden ayrı kaydediliyor. Kaydetme, hata, ekleme, düzenleme, iptal ve silme deneme kopyasında çalıştırıldı
- 2026-12-19 15:56 · K1-19 · Sınıf kartı yeniden tasarlandı (`RoomScene.tsx`, takım D3'ü seçti): tavanda lamba ve ışık huzmesi, duvarda hava üfleyen klima, iç yay doluluk, dış yay klima kademesi (paneldeki kademe sayısına uyuyor). Sayı bilinmiyorsa kesik çizgili yay ve "?". Önceki hava dalgası ve köşe etiketi kalktı. README ve slayt görselleri bu tasarımla yeniden çekilmeli
- 2026-12-19 15:39 · K1-18 · Tıklanabilir öğelere üstüne gelme ve basma efekti. Sınıf, cihaz ve boş sınıf kartlarının tamamı sınıf detayını açıyor (`CardLink.tsx`, kartta `clickable` sınıfı); karttaki ışık düğmesi ayrı çalışıyor
- 2026-12-19 14:52 · K1-16 · Üst menüde TR/EN düğmesi; varsayılan Türkçe, seçim tarayıcıda hatırlanıyor. **Arayüze yeni metin ekleyen herkes** iki dili yan yana yazmalı: `t('Işık', 'Light')` (`src/i18n.ts`). Sunucudan gelen ayar açıklamaları, hatalar ve varsayım metni `src/i18n-server.ts` içinde çevriliyor. Telegram mesajları ve rapor Türkçe kalıyor. Bütün sayfalar İngilizcede tarandı, Türkçe kalan yalnızca ders adları (veri)
- 2026-12-19 14:41 · K1-18 · Takımın seçtikleri: sayfa geçişi (`PageTransition.tsx`, menüdeki yöne göre yandan kayma), menülerde seçili öğeye kayan vurgu (`SlidingHighlight.tsx`), menü simgeleri (`Icon.tsx`, `icons.tsx`), Sınıflar sayfasında filtreler (dolu, boş, ışığı açık, kliması açık), Cihazlar sayfası sınıf sınıf kartlar ve toplam açık güç, yönetim menüsü tek satır (adlar kısaldı: "Enerji varsayımları" menüde "Enerji"; sayfa başlıkları aynı). README ve slaytlardaki ekran görüntüleri eski tasarımda, arayüz bitince yeniden çekilmeli
- 2026-12-19 14:35 · K1-20 · Üst menünün sağında her sayfada hava simgesi ve sıcaklık, tarih, İstanbul saati (`StatusInfo.tsx`). Yeni uç `GET /api/weather`: klimanın kullandığı sıcaklığın aynısı ve gökyüzü (Open-Meteo `weather_code`, `is_day`). Sıcaklık elle girildiyse termometre simgesi çıkıyor. Backend'de 268 test geçiyor
- 2026-12-19 14:22 · K1-19 · Işık kartın içini, klima çevresini boyuyor: ısıtırken alttan yükselen turuncu, soğuturken üstten inen mavi hava dalgası (parçacıklı hâli denendi, takım sadesini seçti); kartın köşesinde simgeli "Isıtıyor" ya da "Soğutuyor" etiketi var. `GET /api/rooms` yanıtına `ac_mode` eklendi (`engine/precool.py`, `ac_direction`; sözleşmeye yazıldı): ön soğutma eşiklerine, arada hedef sıcaklığa bakıyor. Elle dış sıcaklık 35 yazınca kartlar maviye dönüyor. Backend'de 258 test geçiyor
- 2026-12-19 14:17 · K1-17 · Üst menüde koyu/açık tema düğmesi (`ThemeToggle.tsx`, `src/theme.ts`). Seçim yapılmadıysa cihazın temasına uyuyor, seçim tarayıcıda hatırlanıyor. Renkler `index.css` başında iki temaya ayrıldı; yeni renk eklerken ikisine de yazılmalı. Işığı açık sınıf koyu temada parlıyor. Bütün sayfalara iki temada, masaüstü ve telefon genişliğinde bakıldı
- 2026-12-19 14:01 · K1-15 · Ana ekranın üstünde tek satırlık kazanç şeridi (`frontend/src/components/SavingsBanner.tsx`): yalnızca bu ayın TL karşılığı (ilk hâli bugün ve haftayı da gösteriyordu, takım sadeleştirdi), kapalı cihaz varken canlı artıyor. Şeridin koyu yeşil ve sarı renkleri bütün arayüze yayıldı (`index.css` başındaki `--brand`, `--lamp`). Demo kaydı varsa "Örnek veri içerir" yazıyor (`GET /api/energy` yanıtına `has_demo_data` eklendi). Hafta ile ay aynı çıkmasın diye `app.demo` geçmişi 7 günden 30 güne çıktı; herkes bir kez `python -m app.demo` çalıştırmalı
- 2026-12-19 13:46 · K1-14 · Yöneticiye haftalık enerji raporu: `backend/app/services/report.py`, panelde "Haftalık rapor" sayfası (önizleme, gün ve saat), botta `/rapor`. Sayılar enerji paneliyle aynı. "En çok boş kalan", boş sınıfta ışığın ya da klimanın kapalı tutulduğu süreye göre. Backend'de 249 test geçiyor. K1-14 ile K1-20 arası takımın yeni istekleri, `ui-update` dalında yapılıyor (arayüz Kişi 3'ün alanı); bu yüzden kapı 42 yeniden "Bekliyor"
- 2026-12-19 12:28 · K1-11 · `docs/demo-akisi.md` akışı gerçek telefon, tünel ve Telegram ile baştan sona denendi, hepsi çalıştı. B204 sıfıra indikten 35 sn sonra ışık, 65 sn sonra klima kapandı; C302 görevi 63 sn'de açıldı, "Yapıldı" ile 12 sn'de kapandı. 101 karenin hepsi işlendi. C302 komutu B204 boşaldıktan 27 sn sonra çalıştırıldı, provada aynı ana getirilmeli
- 2026-12-19 10:02 · K1-12 · `docs/sunum-goruntu-isleme.md`: üç slaytın metni, konuşma notları, jüri soruları ve sayıların kaynağı (K3-12 slaytları için hazır). Slayt görseli `data/sunum/sayim-ornegi.jpg` yüzler kapalı, commit'lenmiyor, elden verilecek. Hız yeniden ölçüldü: kare başına 12 ms (ekran kartı), 24 ms (işlemci); README'deki eski 47 ms güncellendi
- 2026-12-19 09:04 · Kapı 34 · Denendi ve geçti: yarın 10:00'daki A101 dersi için Open-Meteo tahminiyle (12,7 °C) klima açılışı 09:45 hesaplandı. C302 telefonla boş görününce 30 sn sonra görevliye görev gitti, "Yapıldı" ile 6 sn'de kapandı. Süreler varsayılana döndü
- 2026-12-19 08:53 · K1-08 · Bota `/bos` (ya da "boş sınıf var mı") yazan herkes boş sınıfları görüyor, süre butonla seçiliyor; kural K3-07 ile aynı (`backend/app/services/empty_rooms.py`). Yöneticiye (`TELEGRAM_ADMIN_CHAT_ID`) kamera susunca, geri gelince ve görev gecikince uyarı; süreler Kurallar sayfasından (`alert_camera_min`, `alert_task_min`). Backend'de 211 test geçiyor, sorgu ve üç uyarı gerçek telefonda denendi
- 2026-12-19 08:09 · K1-10 · Çalışan vision servisine 150 kare (367 MB) gönderildi; süreç toplam 9 KB yazdı, proje ve geçici klasörlerde bize ait yeni dosya yok. Veritabanında yalnızca sınıf, sayı ve zaman var, git'te görüntü yok. Not: tünel açıkken kareler Cloudflare üzerinden geçiyor (saklanmıyor ama cihaz dışına çıkıyor), sunumda doğru anlatılmalı
- 2026-12-19 08:09 · K1-09 · Sayı bayatlayınca "bilinmiyor" oluyor ve kapatma yapılmıyordu; kamera geri dönünce ise kapalı kaldığı süre boş sayılıp ışık hemen kapanıyordu. Düzeltildi (`backend/app/services/state.py`): kesintiden sonra bekleme baştan başlıyor. Çalışan sistemde denendi, backend'de 155 test geçiyor. Test verileri için `backend/tests/helpers.py` eklendi
- 2026-12-19 08:03 · Kapı 20 · Takım geçti dedi. Tünelden, gerçek telefonla denendi: ışık süresi panelden kısaltıldı, backend yeniden başlamadan boş B204'ün ışığı kapandı. Kişi sayısıyla klima kademesi 1 → 2 → 3 ve geri değişti. Karar motoru testleri geçiyor (152). Klimanın ayrı kapanması ve panelden kısaltılan görev süresi canlı denenmedi
- 2026-12-19 07:52 · K1-07 · `telegram_bot.py` açık görevleri görevliye butonla gönderiyor, "Yapıldı" görevi kapatıyor (yalnızca `TELEGRAM_CHAT_ID` sohbeti). Panelden kapatılan görevin mesajı da güncelleniyor. Backend'de 152 test geçiyor. Gerçek telefonla denendi: C302 boş kalınca görev geldi, butonla kapandı. Bot `main.py` içinde başlıyor; aynı token'ı aynı anda tek bilgisayar kullanabilir, diğerlerinin `.env` dosyasında boş kalmalı
- 2026-12-19 06:56 · K1-06 · 54 fotoğrafta (0–3 kişi) 51'i tam doğru (%94), hata en fazla 1 kişi, dolu oda hiç boş sanılmadı. Aynı kişiyi iki kez sayma düzeltildi, aynı karelerde 53/54 oldu. Kalabalık sınıf ölçülmedi. Ayrıntı `vision/README.md` içinde
- 2026-12-19 06:26 · K1-05 · `count` artık son 5 karenin ortancası, `raw` ham sayı. Pencere `.env` ile değişir (`SMOOTHING_WINDOW`). 16 test geçiyor. Kapı denemesinin kayıtlı sayılarında B204'teki oynama 26'dan 7'ye, B205'teki 10'dan 6'ya indi; değişim yaklaşık 6 sn gecikmeyle yansıyor
- 2026-12-19 06:14 · K1-13 · Sınıf kartlarına ışık tuşu eklendi (`backend/app/api/rooms.py`, `frontend/src/components/LightSwitch.tsx`; API tipleri yenilendi). Backend'de 41 test geçiyor, tarayıcıda açma, kapama ve cihazın yanıt vermemesi denendi. Aşağıdaki K2-06 notu doğrulandı: uzun süredir boş B205'te elle açılan ışık 7 sn içinde geri kapandı
- 2026-12-19 05:44 · Kapı 2 ve 8 · Takım geçti dedi. B205'te denendi: biri varken ışık açık kaldı, 30 sn boş kalınca kapandı. Karar: ışığı sınıfa giren kişi açar, otomatik açma kuralı yok. Kişi 2'ye not (K2-06): `empty_since` ışığın açıldığı anı hesaba katmıyor, uzun süredir boş sınıfta açılan ışık birkaç saniyede geri kapanabilir
- 2026-12-19 05:30 · K1-04 · Gerçek telefonla tünel üzerinden denendi: üç sınıfta 71 kare sayıldı, boş kalan sınıfların simüle ışığı kapandı (bekleme süresi deneme için 6 sn)
- 2026-12-19 05:21 · K1-04 · `vision/tunnel.py` tüneli açıp telefon için QR basıyor. Kampüs ağı QUIC'i engellediği için TCP (`http2`) kullanılıyor. Tünel üzerinden gerçek YOLO + backend + simülatör denendi: fotoğrafta 3 kişi, boş karede ışık kapandı. Gerçek telefonla deneme kaldı
- 2026-12-19 04:49 · K1-03 · Form okuyucu 1 MB'tan büyük kareleri geçici dosyaya yazıyordu; kapatıldı (`app/privacy.py`), istek 10 MB ile sınırlı. Test, kare işlenirken hiçbir dosyanın yazılmadığını denetliyor
- 2026-12-19 04:49 · K1-02 · `POST /frame` sayıyı döndürüp `BACKEND_URL` adresine iletiyor; backend kapalıyken de 200 dönüyor. 9 test geçti, gerçek YOLO ve sahte backend ile denendi (gerçek backend K2-03 ile gelecek)
- 2026-12-19 04:35 · K2-02 · Repodaki `docker-compose.yml` ve `mosquitto.conf` ile Windows'ta `docker compose up -d` çalışıyor: kap sağlıklı, komut/durum mesajları, retained ve yeniden başlatmada koruma geçti
- 2026-12-19 04:32 · K2-02 · `docker-compose.yml` Windows'ta Docker ile denendi: kap sağlıklı, komut/durum mesajları, retained ve yeniden başlatmada koruma geçti. Repoda `mosquitto.conf` olmadığı için geçici bir conf kullanıldı; asıl dosyayla deneme kaldı
- 2026-12-19 04:11 · K1-01 · YOLO26n RTX 4060'ta `cuda:0` ile çalışıyor, kare başına yaklaşık 47 ms. Örnek karede 4/4, salon fotoğrafında 3/3 kişi doğru sayıldı
- 2026-12-19 03:50 · O-01, K1-01 · `docs/contracts.md` taslağı, `detector.py`, `eval/count_image.py` ve `vision/requirements.txt` eklendi (commit 90bf3a2)

### Kişi 2

- 2026-12-19 08:23 · K2-13 · Karar motoru bir cihazı kapatınca `auto_offs` kaydı açılıyor; süre cihaz kapandığını bildirince başlıyor, yeniden açılınca ya da 18:00'de (İstanbul) bitiyor. kWh = süre × cihaz gücü, TL ve CO₂ ayarlardan (yer tutucu: 3 TL/kWh, 0,44 kg/kWh). `GET /api/energy` sınıf başına ve toplamı, varsayım metniyle döndürüyor (K3-08 için). Uçtan uca denemede cihazın yanıtı kayıttan önce gelince ışık sayılmıyordu; kayıt artık komuttan önce açılıyor
- 2026-12-19 08:23 · K2-12 · `precool.py`: temel + kademeli sıcaklık eki (soğutma ve ısıtma) + doluluğa orantılı ek, 45 dk üst sınır, sınav ×1,5 ve bir kademe güçlü. Karar motoru iptal edilmemiş dersten önce klimayı açıyor; pencerede kapatma kuralı çalışmıyor, ders başlayınca boş sınıfta klima en az `ac_off_after_min` daha açık. `GET /api/precool` planı gösteriyor. Uçtan uca: A101'de 15 dk sonraki sınav için gerçek tahminle (6,5 °C, ısıtma) 51 dk'lık pencere, klima kademe 3'e geçti
- 2026-12-19 08:23 · K2-11 · `weather.py`: Open-Meteo saatlik tahmini (anahtar yok, yalnızca konum gider; `.env`: `WEATHER_LATITUDE/LONGITUDE`, varsayılan İstanbul), 30 dk bellekte; servis düşerse eski tahmin, hiç yoksa "bilinmiyor". Demo için `weather_override_c` ayarı. Gerçek servisten 96 saatlik tahmin alındı. Backend'de 200 test geçiyor
- 2026-12-19 07:31 · K3-05 · Kullanıcı istedi, Kişi 2 yaptı. Backend: `POST/PATCH/DELETE /api/rooms`, `GET/PATCH /api/devices` (sınıf kodu MQTT'ye uygun olmalı). Panel: "Sınıflar ve cihazlar" (ekle, düzenle, cihaz gücü, onaylı silme) ve "Ders programı" (ekle, iptal/geri al, sınav işareti, sil; saatler İstanbul, sunucuya UTC). Tarayıcıda denendi: B204 kapasite/güç değişti, D101 eklenip silindi, 09:00 İstanbul dersi 06:00Z kaydedildi
- 2026-12-19 07:31 · K3-04 · Kullanıcı istedi, Kişi 2 yaptı. "Kurallar" sayfası: dört bekleme süresi ve düzenlenebilir doluluk kademeleri tablosu; sunucunun Türkçe hataları ilgili alanın altında. Tarayıcıda denendi: sırasız kademe reddedildi, geçerli değişiklik kaydedildi
- 2026-12-19 07:31 · K3-06 · Kullanıcı istedi, Kişi 2 yaptı. `.env` içindeki `ADMIN_PASSWORD` ile giriş (`/api/auth/login`), imzalı ve 12 saat geçerli anahtar; ayar, program, sınıf ve cihaz değiştiren uçlar korumalı. Panelde giriş ekranı, çıkış, süresi dolunca uyarıyla giriş ekranına dönüş. Backend'de 145 test geçiyor, `npm run build` ve `lint` temiz; API tipleri yenilendi
- 2026-12-19 07:11 · K2-10 · Karar motoru için 59 birim testi (`test_decision.py`, `test_tiers.py`): ayrı bekleme süreleri, elle açılan ışık, kademe sınırları, bilinmeyen sayı, görev kuralı, saflık. Backend'de toplam 122 test geçiyor
- 2026-12-19 07:11 · K2-09 · IoT'siz sınıf `task_after_min` dakika boşsa karar döngüsü görev açıyor; açık görev varken ya da aynı boş kalma döneminde yenisi açılmıyor. `GET /api/tasks`, `POST /api/tasks/{id}/done`; Telegram botu (K1-07) için `app/services/tasks.py` (`open_tasks`, `complete_task`). Uçtan uca: C302 boşalınca tek görev açıldı, "yapıldı" sonrası yenisi açılmadı
- 2026-12-19 07:11 · K2-08 · `GET/PATCH /api/settings` (biri geçersizse hiçbiri kaydedilmez, hatalar Türkçe) ve `/api/schedule` (ekle, listele, `PATCH` ile iptal, sil; saatler UTC'ye çevrilir). Bütün eşikler `app/settings_catalog.py` tanımlarıyla veritabanında; panelden değişen eşik bir sonraki turda karara yansıyor (test var, kapı 20'nin ilk yarısı)
- 2026-12-19 07:11 · K2-07 · `tiers.py`: doluluk yüzdesi → `ac_tiers` listesinden kademe ve hedef sıcaklık. Klima açıksa ayarlanıyor, kendiliğinden açılmıyor. Uçtan uca: B205'te 24/30 kişi → kademe 3, 23 °C
- 2026-12-19 07:11 · K2-06 · Işık `light_off_after_min`, klima `ac_off_after_min` ile ayrı kapanıyor. Kişi 1'in kapı 8 notu düzeltildi: bekleme, sınıfın boşaldığı ya da cihazın açıldığı andan (hangisi sonraysa) sayılıyor (`devices.on_since`, eski veritabanına açılışta ekleniyor). Uçtan uca: boş B204'te elle açılan ışık 7 sn sonra kapandı (bekleme 6 sn); önceden 30 sn'lik tekrar engeli yüzünden açık kalıyordu, o da düzeltildi
- 2026-12-19 05:02 · K2-05 · `seed.py`: dört demo sınıfı ve cihazları, varsayılan ayarlar (açılışta eksikler eklenir). `decision.py`: boş kalan sınıfın ışığı `light_off_after_min` sonra kapanır; sayı bilinmiyorsa kapatma yok. Karar döngüsü 5 sn'de bir çalışıyor. Uçtan uca denendi (Mosquitto + backend + sim): B204 boşalınca tek komutla ışık kapandı, `GET /api/rooms` bunu gösterdi
- 2026-12-19 05:02 · K2-04 · `simulator/sim.py`: B204, B205, A101 için ışık ve klima; `set` komutunu doğrulayıp uyguluyor, `state` retained yayınlıyor. 13 test geçiyor
- 2026-12-19 05:02 · K2-03 · `POST /api/occupancy` (204/404/422) ve `GET /api/rooms` sözleşmedeki biçimde; cihaz durumları MQTT `state` konusundan okunuyor, broker kapalıyken backend çalışmaya devam ediyor. Backend'de 39 test geçiyor
- 2026-12-19 04:29 · K2-02 · `docker-compose.yml` ve `mosquitto/config/mosquitto.conf` yazıldı (yalnızca 127.0.0.1, retained kalıcı). Yapılandırma Homebrew Mosquitto ile denendi: yayın/abonelik, retained, yeniden başlatmada koruma geçti. Bu Mac'te Docker yok, compose henüz çalıştırılmadı
- 2026-12-19 04:18 · K2-01 · FastAPI iskeleti (`GET /api/health`), `.env` okuma, SQLite modelleri (Room, Device, OccupancyReading, Schedule, Setting, Task), UTC saklama; 13 test geçiyor

### Kişi 3

- 2026-12-19 20:09 · K3-11 · README güncellendi: "Tasarım kararları" tablosu (karar, neden, kanıt) eklendi ve kodla karşılaştırıldı (karar motoru testleri 84 değil 92). Haftalık rapor, dil ve tema, tanıtım sitesi satırları eklendi; üç ekran görüntüsü yeni tasarımla yeniden çekildi (örnek veri).
- 2026-12-19 18:33 · Z-04 · Tanıtım sitesi uygulamanın yeni hâline göre güncellendi (`ui-update`, 9c41139): "Panel" bölümünde okul, ofis, koyu tema ve İngilizce ekran görüntüleri (`site/img/`, örnek veriyle, geçici bir kopyada çekildi), özellik listesi, gizlilik ve doğruluk ölçümleri. 290 kW (2024) solda, 70 kW (2029) sağda. Üstte EcoSpace yazısı var; kaydırınca yerine uygulamanın logosu geliyor. Pilot çağrısı kaldırıldı, sayfa yol haritası ve kaynaklarla bitiyor. Eksik: demo videosu, yönetim paneli görüntüleri
- 2026-12-19 16:20 · Z-04 · `site/` içinde tek sayfalık tanıtım sitesi: düz HTML, CSS ve JS, backend'e bağlanmaz, `site/index.html` çift tıklanınca açılır. Açılış "kampüsten dünyaya" PDF'inin kapağı; 290 kW → 70 kW geçişi, boşalan sınıf canlandırması ve tasarruf hesaplayıcısı var. Masaüstü ve telefon genişliğinde denendi. PDF'teki %12,4 araştırmada üst sınır (%1,79–%12,41), sitede "%12,4'e varan" yazıyor; sunumda da düzeltilmeli
- 2026-12-19 10:37 · K3-11, K3-12 · Öne çıkan mesaj artık enerji tasarrufu: README'de "Enerji tasarrufu" bölümü en üste alındı (örnek hesap, resmî fiyat ve emisyon kaynakları, sınırlar), kapak slaydına "Boş sınıfa enerji harcatmaz" ve 7 kWh, 42 TL örneği eklendi. Enerji ekran görüntüsü resmî değerlerle yeniden çekildi
- 2026-12-19 10:28 · K3-12 · 13 slaytlık sunum hazır (11 slayt + demo çalışmazsa 2 yedek), K1-12 ve K2-16 metinleri konuşma notu olarak içinde; dosya Emir'de, ekip paylaşılan bağlantıdan ya da PDF'ten açacak. Demo adımları, roller, hazırlık listesi ve sorun tablosu `docs/demo-akisi.md` içinde. Akış gerçek backend, MQTT ve simülatörle denendi: ışık 34 sn, klima ve C302 görevi 64 sn sonra. Telefon, tünel ve Telegram bu denemede yoktu (K1-11 ve O-03'te denenmeli)
- 2026-12-19 10:17 · K2-16 · Kullanıcı istedi, Kişi 3 yaptı. `docs/sunum-karar-motoru.md`: üç slaytın metni, konuşma notları, jüri soruları ve sayıların kaynağı (K3-12 slaytları için hazır, K1-12 ile aynı biçimde). Örnekler gerçek karar motoruna hesaplatıldı. Yer tutucular için resmî kaynak bulundu: 5,93 TL/kWh (EPDK, 4 Nisan 2026, vergisiz) ve 0,474 kg CO₂/kWh (Enerji Bakanlığı, 2022); kod varsayılanları değişmedi, demodan önce panele girilmeli. Bölümü anlatacak Kişi 2 notları okusun
- 2026-12-19 09:57 · K3-11 · README yazıldı: sorun, özellikler, mimari şema, kurulum ve çalıştırma, testler, gizlilik, enerji hesabı, ölçeklenebilirlik, bilinen sınırlar. Kurulum komutları projenin temiz bir kopyasında denendi (vision yalnızca paket çözümlemesine kadar, Mac'te). Ekran görüntüleri `docs/images/` içinde, demo verisiyle. Ekip tablosundaki adları herkes kontrol etsin
- 2026-12-19 09:57 · K3-10 · Sınıf kartı artık ışığa göre aydınlanıyor ya da kararıyor, böylece kapanma uzaktan da görülüyor. Boş duran "Cihazlar" ve sınıf detayı sayfaları dolduruldu (MQTT kopukluğu uyarısı, dersler, hazırlık planı, açık görev). Yazı tipi Lexend, projeye gömülü (internetsiz çalışır). Türkçe metinler gözden geçirildi, enerji metni backend'de düzeltildi (`0,44`). 14 adres telefon genişliğinde taşmıyor, kart kontrastları WCAG AA'yı geçiyor
- 2026-12-19 09:45 · K2-15 · Kullanıcı istedi, Kişi 3 yaptı. Broker kapanıp açılınca bağlanma zaten çalışıyordu (3 sn). Sessiz kopma (uyku, Wi-Fi geçişi) ise 90 sn'de fark ediliyordu ve o sırada verilen eski komut ağ dönünce uygulanıyordu; keepalive 10 sn ve komutlarda QoS 0 ile artık 15 sn'de fark ediliyor, eski komut uygulanmıyor (iki durum da gerçek broker'la ölçüldü). Hava durumu zaten yeniden deniyordu; gerçek HTTP kesintisiyle test eklendi
- 2026-12-19 09:45 · K2-14 · Kullanıcı istedi, Kişi 3 yaptı. `python -m app.demo` demoyu tek komutla başlangıca alıyor (dersler çalıştığı ana göre, 7 günlük enerji geçmişi, kısa bekleme süreleri, cihazlar açık); sistem çalışırken de güvenli. `--canli` kamerasız sınıflara örnek sayım gönderiyor. Üretilen enerji kayıtları örnek veri: panel bunu yazıyor, sunumda da söylenmeli. Uçtan uca denendi, backend'de 240 test geçiyor. Ayrıntı `backend/README.md` içinde
- 2026-12-19 08:38 · K3-09 · "Ön soğutma" sayfası: sıradaki derslerin planı (açılış saati, sürenin dökümü, dış sıcaklık) ve bütün parametreler; kaydedince plan hemen yenileniyor. "Sınav takvimi" ve "Enerji varsayımları" sayfaları eklendi. Tarayıcıda gerçek backend ve Open-Meteo tahminiyle denendi: elle 35 °C girince plan soğutmaya döndü, geçersiz değer reddedildi, sınav eklendi. Kurallar sayfasının telefonda yana taşması da düzeltildi
- 2026-12-19 08:38 · K3-08 · Enerji paneli `GET /api/energy` verisini bugün, son 7 ve 30 gün için gösteriyor: toplam ve sınıf başına kWh, TL, CO₂, önlenen süreler; varsayımlar ve cihaz güçleri sayfada açık. Bilinen kayıtla denendi (6 sa × 2 kW + 3 sa × 0,3 kW = 12,9 kWh). Birim fiyat ve emisyon faktörü hâlâ yer tutucu, sunumdan önce kaynağıyla girilmeli
- 2026-12-19 08:38 · K3-07 · Boş sınıf bulucu: sayısı 0 olan ve seçilen süre boyunca (varsayılan 1 saat) dersi başlamayacak sınıflar. İptal edilen ders yok sayılıyor; kişi sayısı bilinmeyen sınıflar ayrı bölümde. Hesap arayüzde (`/api/rooms` + `/api/schedule`), Telegram sorgusu (K1-08) aynı kuralı kullanmalı
- 2026-12-19 05:11 · K3-03 · Dashboard `GET /api/rooms` verisini 2 sn'de bir gösteriyor: kişi sayısı, doluluk, ışık ve klima durumu. Sayı bilinmiyorsa ve backend kapalıysa bunu yazıyor, bağlantı gelince kendiliğinden düzeliyor. Tipler OpenAPI şemasından üretildi (`npm run api:types`)
- 2026-12-19 05:11 · K3-02 · `/kamera?sinif=B204` sayfası 2 sn'de bir kareyi `POST /frame` ile gönderip sayıyı gösteriyor. Gerçek backend, MQTT ve simülatörle uçtan uca denendi: sayı 0'a inince ışık kapandı. Kamera görüntüsü ve YOLO sahteydi; gerçek telefonla deneme K1-04 (tünel) sonrasına kaldı. Vite `/api` ve `/frame` isteklerini servislere ilettiği için tünel yalnızca `5173` portuna açılmalı
- 2026-12-19 04:24 · K3-01 · `frontend/` iskeleti kuruldu (Vite, React, TypeScript, react-router). Panel, yönetim ve kamera sayfalarının kabukları hazır; derleme ve lint temiz, tüm adresler tarayıcıda açılıyor
