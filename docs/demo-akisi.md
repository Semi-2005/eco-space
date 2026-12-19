# Demo akışı

Sunumda "Şimdi canlı gösterelim" slaytı açıkken yapılır, yaklaşık 2,5 dakika sürer. Aşağıdaki süreler gerçek backend, simülatör ve MQTT ile ölçüldü (2026-12-19); telefon ve Telegram bu ölçümde yoktu, provada onlarla birlikte denenmeli.

**Roller:** Anlatan (panel), telefoncu (B204'ü sayan telefon), terminalci (C302 komutu ve Telegram'ın göründüğü telefon).

## Hazırlık (sunumdan 15 dakika önce)

Komutlar repo kökündeki `.venv` ile verildi. Windows'ta `../.venv/bin/python` yerine `..\.venv\Scripts\python` yazın.

1. `.env` içinde `ADMIN_PASSWORD`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` dolu olsun. Bot anahtarı yalnızca demo bilgisayarında bulunsun; iki bilgisayar aynı anda kullanamaz.
2. Servisleri [README](../README.md#çalıştırma) sırasıyla başlatın: broker, backend, simülatör, vision, arayüz. Sonra `vision/tunnel.py` ile tüneli açın.
3. Panelde Yönetim'e giriş yapın. Enerji varsayımları sayfasına fiyat **5,93**, emisyon **0,474** girin (bir kez yeter, sıfırlama silmez).
4. "Cihazlar" sayfasında bağlantı uyarısı olmadığına bakın.
5. Tarayıcıda üç sekme hazır dursun: Sınıflar, Boş sınıflar, Yönetim → Ön soğutma.
6. Bilgisayarda bildirimleri kapatın, ekranın uyumasını engelleyin, telefonu şarja takın.

## Sahneye çıkmadan 2 dakika önce

Her provada da buradan başlayın.

```bash
cd backend && ../.venv/bin/python -m app.demo
```

Ayrı bir terminalde, açık kalsın:

```bash
cd backend && ../.venv/bin/python -m app.demo --canli B205=26 A101=0 C302=14
```

Yaklaşık 35 saniye sonra A101 kararır. Panel şöyle görünmeli: A101 karanlık, B204 ve B205 aydınlık, C302'de 14 kişi.

## Sahnede

| Süre | Ne yapılır | Ekranda ne olur | Ne söylenir |
|---|---|---|---|
| 0:00 | Telefoncu QR'ı önceden açtığı sayfada "Sayımı başlat"a basar, kamerayı 2–3 kişiye tutar | B204'ün sayısı birkaç saniyede gelir | "Bu telefon şu an sınıf kamerası. Panele görüntü değil, yalnızca sayı geliyor." |
| 0:20 | Kişiler kadrajdan çıkar. **Aynı anda** terminalci aşağıdaki C302 komutunu çalıştırır | B204 ve C302 sıfıra iner | "Herkes çıktı. Normalde ışık 10 dakika bekler, sahne için 30 saniyeye indirdik." |
| 0:30 | Beklerken "Boş sınıflar" sekmesini açın, sonra Sınıflar'a dönün | Boş sınıflar ve sıradaki dersleri | "Öğrenci de bu bilgiyi kullanıyor: şu an nerede çalışabilirim?" |
| 1:00 | B204 kartını gösterin | **B204 kararır**, yaklaşık 30 saniye sonra kliması da kapanır | "Kimse düğmeye basmadı." |
| 1:25 | Telegram'ın açık olduğu telefonu gösterin, "Yapıldı"ya basın | C302 görevi gelir ve kapanır | "Bu sınıfta akıllı cihaz yok. Aynı karar görevliye mesaj olarak gidiyor." |
| 1:45 | Ön soğutma sekmesinde "Elle dış sıcaklık" alanına 35 yazıp kaydedin | A101 sınavının süresi uzar (ölçümde 36 dakikadan 67,5 dakikaya), neden uzadığı altında yazar | "Yarın hava 35 derece olsaydı klima bir saatten fazla önce açılacaktı." |
| 2:15 | Slaytlara dönün | Kapanış slaytı | |

Terminalcinin komutu: çalışan `--canli` penceresinde Ctrl+C, ardından hemen:

```bash
cd backend && ../.venv/bin/python -m app.demo --canli B205=26 A101=0 C302=0
```

Ölçülen süreler, sınıf boşaldıktan sonra: ışık 34 sn, klima 64 sn, C302 görevi 64 sn. Telefonda sayı son 5 karenin ortancası olduğu için bunlara yaklaşık 6 saniye eklenir.

## Bir şey ters giderse

| Sorun | Hemen yapılacak |
|---|---|
| Telefon ya da tünel çalışmıyor | `--canli` komutuna `B204=3` ekleyin, "herkes çıktı" derken `B204=0` ile yeniden çalıştırın. Sayının elle verildiğini söyleyin |
| Işık 1 dakikada kapanmadı | B204'te hâlâ kişi sayılıyor olabilir: kartta sayıya bakın, kamerayı boş duvara çevirin |
| Sayı "Bilinmiyor" | Telefon ekranı kapanmıştır. Sayfayı öne alıp sayımı yeniden başlatın |
| "Cihazlar" sayfasında MQTT uyarısı | Broker'ı başlatın; backend ve simülatör kendiliğinden bağlanır |
| Telegram mesajı gelmedi | Panelde C302'nin adına tıklayın, açık görev orada da görünür |
| İnternet koptu | Telefonun hotspot'una geçip tüneli yeniden açın. Işık, klima ve elle sıcaklık internetsiz çalışır |
| Hiçbiri olmuyor | Sunumun sonundaki iki yedek slaytı ya da yedek videoyu açın |

## Sunum sırası ve süreler

Süreler tahmindir, provada saat tutun.

| Slayt | Anlatan | Süre |
|---|---|---|
| Kapak, sorun, nasıl çalışıyor | Kişi 3 | 1,5 dk |
| Sayım, yöntem, gizlilik ([notlar](sunum-goruntu-isleme.md)) | Kişi 1 | 2 dk |
| Karar, sınav hazırlığı, enerji ([notlar](sunum-karar-motoru.md)) | Kişi 2 | 2 dk |
| Demo | Hepsi | 2,5 dk |
| Kapanış | Kişi 3 | 0,5 dk |

Toplam yaklaşık 8,5 dakika. **Süre 5 dakikayla sınırlıysa** yöntem, sınav hazırlığı ve enerji slaytlarını atlayın; sınav hazırlığı demoda zaten görünüyor.

## Söylemeyin

- Demodaki ışık ve klimalar için "gerçek cihaz": simüle, mesajlar gerçek MQTT
- B205, A101 ve C302 sayıları için "kamera sayıyor": onlar örnek sayım, kamera yalnızca B204'te
- Enerji sayfasındaki geçmiş için "tasarruf ettik": demo için üretildi
