# Demo akışı

Sunumda "Şimdi canlı gösterelim" slaytı açıkken yapılır, **1,5 dakikadan kısa** sürer. Canlıda tek bir hikâye anlatılır:

> Kamera sayar → herkes çıkar → ışık ve klima kendiliğinden kapanır → akıllı cihazı olmayan sınıf için görevliye mesaj gider → tek tıkla aynı sistem ofis olur.

Kalan özellikler demoyu uzatmasın diye slaytta ya da sitede gösterilir: [Canlı göstermediklerimiz](#canlı-göstermediklerimiz).

## Roller

| Kişi | Elinde | Sahnede ne yapar |
|---|---|---|
| **Yiğit** | Sunum bilgisayarı | Paneli gösterir ve demoyu anlatır; sonda Ofis'e basar |
| **Emir** | Kamera sayfası açık telefon | Önce kişileri, sonra boş duvarı gösterir |
| **Semi** | Telegram'ı açık telefon (görevli) | Önce kadrajda durur, sonra çıkar; gelen görevi okur, "Yapıldı"ya basar |

## Hazırlık (sunumdan 15 dakika önce)

1. Demo bilgisayarında gereksiz her şeyi kapatın: oyun, müzik, fazla tarayıcı sekmesi. Bellek dolunca sayım durur.
2. Proje klasöründeki **`demo-baslat.cmd`** dosyasına çift tıklayın. Broker, simülatör, sunucu, bot, sayım, panel ve tünel sırayla açılır, demo başa alınır; panel yaklaşık 1 dakikada hazır olur. Pencere demo bitene kadar **açık kalır**, kapanırsa hepsi kapanır. Küçültmek sorun değil.
3. "Telefon adresi açıldı" yazınca (1–3 dakika) **Emir** QR'ı okutup kamera iznini verir. Adresi daha önce denemesin; okul ağı "yok" yanıtını bir dakika hatırlıyor.
4. Açılan Yönetim sekmesinde giriş yapın. İki sekme hazır dursun: **Sınıflar** ve **Yönetim → Kurallar**. Enerji varsayımlarında fiyat **5,93**, emisyon **0,474** olsun (bir kez yeter, sıfırlama silmez).
5. Semi botun sohbetini açsın. Bildirimleri kapatın, telefonları şarja takın.

Bot anahtarı yalnızca demo bilgisayarında bulunsun; iki bilgisayar aynı anda kullanamaz. `.env` içinde `ADMIN_PASSWORD`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (Semi), `TELEGRAM_ADMIN_CHAT_ID` (Yiğit) dolu olmalı; eksikse başlatıcı söyler.

Başlatıcı penceresine harf yazıp Enter'a basın:

| Harf | Ne yapar |
|---|---|
| `b` | Demoyu başa alır (yaklaşık 25 sn). Önce Emir sayımı durdursun |
| `k` | QR'ı büyük açar |
| `d` | Servislerin ve sınıfların durumu, boş bellek |
| `y` | Telefonsuz yedek: B204'te 3 kişi; ikinci basışta boşalır |
| `q` | Hepsini kapatır |

Çöken ya da yanıt vermeyen servis kendiliğinden yeniden açılır. Windows dışında ya da elle başlatmak için: servisleri [README](../README.md#çalıştırma) sırasıyla açın, `vision/tunnel.py` ile tüneli kurun, sonra `backend/` klasöründe `python -m app.demo --sahne` çalıştırın.

## Sahneye çıkmadan 1 dakika önce

Her provada da buradan başlayın: başlatıcıda **`b`** yazıp Enter'a basın, "HAZIR" yazısını bekleyin. Panel şöyle görünmeli: A101 karanlık, B204 ve B205 aydınlık, B204'te "?", C302'de yaklaşık 14 kişi.

Bekleme süreleri sahne için kısalır: ışık 15, klima 30, görev 35 saniye (normalde 10, 15 ve 15 dakika). Görev klimadan yaklaşık 5 saniye sonra gelir. B204 boşalınca C302 de kendiliğinden boşalır, sahnede komut yazılmaz.

## Sahnede

| Süre | Kim ne yapar | Ekranda ne olur | Yiğit ne söyler |
|---|---|---|---|
| 0:00 | **Emir** telefonu Semi ile Yiğit'e tutar, "Sayımı başlat"a basar | B204'te **2** yazar | "Bu telefon şu an sınıf kamerası. Panele görüntü değil, yalnızca sayı geliyor." |
| 0:15 | **Semi** kadrajdan çıkar, **Emir** telefonu boş duvara çevirir | 5 saniye içinde **0** | "Ders bitti, herkes çıktı, ışık ve klima açık kaldı. Normalde 10 dakika bekler; sahne için 15 saniyeye indirdik." |
| 0:36 | Kimse bir şeye dokunmaz | **B204 kararır** | "Kimse düğmeye basmadı." |
| 0:50 | | B204'ün **kliması kapanır** | "Ardından klima. Kamera susarsa sistem tahmin yürütmüyor, hiçbir şeyi kapatmıyor." |
| 0:56 | **Semi** telefonunu jüriye tutar, görevi okur, "Yapıldı"ya basar | Telegram'da C302 görevi, sonra ✅ | "Her sınıfta akıllı cihaz yok. Orada aynı karar görevliye mesaj oluyor." |
| 1:10 | **Yiğit** Kurallar sekmesinde **Ofis**'e basar, üst menüden Odalar'a geçer | B204 → Toplantı Salonu, dersler → toplantı | "Bu yalnızca okul için değil: tek tıkla aynı sistem ofiste." |
| 1:20 | Slaytlara dönülür | Kapanış slaytı | |

Ölçülen süreler, B204 sıfıra indikten sonra: ışık 15, klima 30, görev 36 saniye (2026-12-19, ayrı bir kopyada dört deneme; görev her seferinde klimadan 5–6 saniye sonra geldi). Kadraj boşalınca sayının sıfıra inmesi yaklaşık 5 saniye sürer. Gerçek telefon, tünel ve Telegram'la denemede: ışık 16, klima 30, görev 37 saniye.

Yeni provadan önce `b` yazın; panel Okul'a da döner.

## Canlı göstermediklerimiz

| Özellik | Neden canlı değil | Nerede | Nasıl gösterilir |
|---|---|---|---|
| Sınav hazırlığı (ön soğutma) | Sayfa, alan ve hesap anlatmak 30 saniye alır | **Slayt**, hazır | Slaytta 10 + 20 + 9 dk × 1,5 hesabı var. Ekran görüntüsü yeni tasarımla değişecek |
| Enerji hesabı: kWh, TL, CO₂ | Demodaki geçmiş örnek veri, canlı gösterirsek ölçüm sanılır | **Slayt**, hazır | Tek sınıf, tek öğleden sonra örneği |
| Kamera susarsa kapatmaz | Uyarının gelmesi 5 dakika sürer | **Slayt**, hazır | Karar slaytındaki son satır vurgulu; demoda da bir cümleyle söyleniyor |
| `/bos`, `/rapor`, yönetici uyarısı | Üç ayrı telefon mesajı, ana hikâyeyi böler | **Yeni slayt** | "Telegram'da herkesin işi farklı": yan yana üç gerçek ekran görüntüsü. Öğrenci boş sınıfı sorar, görevli görevi kapatır, yönetici haftalık raporu alır. 25 sn |
| Ofis modunun ayrıntıları | Demoda tek tıkla görünüyor | **Kapanış slaytı** | Tek satır: "Bugün okul, yarın ofis: kurallar aynı, dil değişir" ve sitenin QR kodu |
| Yönetim paneli: kurallar, sınıflar, program | Form doldurmak sahnede sıkıcı | **Site** | Üç ekran görüntüsü: kurallar, ders programı, sınıflar |
| Boş sınıf bulucu, kart filtreleri, Cihazlar sayfası | Ana hikâyeye katkısı az | **Site** | Özellik kartları |
| İngilizce, koyu ve açık tema, telefon görünümü | Jüriye tek cümle yeter | **Site** | Aynı ekranın yan yana görüntüleri |
| Doğruluk ve gizlilik ölçümleri | Canlı ölçülmez | **Slayt**, hazır; ayrıntısı **sitede** | 54 fotoğrafın 51'i doğru; 367 MB kareye karşılık diske 9 KB |

Sitenin sırası: 1) tek cümle ve ana ekran görüntüsü, 2) 90 saniyelik demo videosu (yedek video da bu), 3) nasıl çalışır: kamera, sayı, karar, 4) özellik kartları, 5) gizlilik ve ölçümler, 6) bilinen sınırlar, ekip ve GitHub bağlantısı. Site yetişmezse kapanış slaytındaki QR, aynı içeriği anlatan GitHub README'sine gider.

Üç Telegram görüntüsü provada çekilsin; kişisel sohbetler ve telefon numarası görünmesin.

## Bir şey ters giderse

| Sorun | Hemen yapılacak |
|---|---|
| Telefon ya da tünel çalışmıyor | Emir sayımı durdurur. Başlatıcıda `y` yazın: B204'te 3 kişi görünür. "Herkes çıktı" derken yeniden `y` yazın. Sayının elle verildiğini söyleyin |
| Işık 40 saniyede kapanmadı | B204'te hâlâ kişi sayılıyor olabilir: kartta sayıya bakın, kamerayı boş duvara çevirin |
| Işık erken kapandı | Kamera başta boş yere bakmıştır. Önce kişilere tutun, sonra "Sayımı başlat"a basın; B204 kartından ışığı açıp devam edin |
| Sayı "?" oldu | Telefon ekranı kapanmıştır. Sayfayı öne alıp sayımı yeniden başlatın. Yine gelmiyorsa başlatıcıda `d` yazıp `sayim` satırına bakın |
| "Cihazlar" sayfasında MQTT uyarısı | Docker Desktop'ı açın; broker onunla açılır, gerisi kendiliğinden bağlanır |
| Telegram mesajı gelmedi | Panelde C302'nin adına tıklayın, açık görev orada da görünür |
| İnternet koptu | Telefonun hotspot'una geçin; tünel yeni adresle kendiliğinden kurulur ama 1–3 dakika sürer ve Emir yeni QR'ı okutur. Beklemeyecekseniz `y`. Işık ve klima internetsiz çalışır |
| Hiçbiri olmuyor | Sunumun sonundaki iki yedek slaytı ya da yedek videoyu açın |

## Sunum sırası ve süreler

Süreler tahmindir, provada saat tutun.

| Slayt | Anlatan | Süre |
|---|---|---|
| Kapak, sorun, nasıl çalışıyor | Emir | 1,5 dk |
| Sayım, yöntem, gizlilik ([notlar](sunum-goruntu-isleme.md)) | Yiğit | 2 dk |
| Karar, sınav hazırlığı, enerji ([notlar](sunum-karar-motoru.md)) | Semi | 2 dk |
| Telegram'da herkesin işi farklı (yeni) | Semi | 0,5 dk |
| Demo | Hepsi | 1,5 dk |
| Kapanış | Emir | 0,5 dk |

Toplam yaklaşık 8 dakika. **Süre 5 dakikayla sınırlıysa** yöntem, enerji ve Telegram slaytlarını atlayın.

## Söylemeyin

- Demodaki ışık ve klimalar için "gerçek cihaz": simüle, mesajlar gerçek MQTT
- B205, A101 ve C302 sayıları için "kamera sayıyor": onlar örnek sayım, kamera yalnızca B204'te
- Enerji sayfasındaki geçmiş için "tasarruf ettik": demo için üretildi
