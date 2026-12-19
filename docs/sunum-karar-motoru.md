# Sunum: karar motoru ve enerji hesabı (Kişi 2)

Üç slayt, yaklaşık 2 dakika; görüntü işleme bölümünden ([sunum-goruntu-isleme.md](sunum-goruntu-isleme.md)) hemen sonra gelir.
Slaytta az yazı durur, asıl anlatım konuşma notundadır. Sayıların kaynağı en alttaki tabloda; slayta başka sayı eklemeden önce oraya bakın.

## Slayt 1 · Emin değilse kapatmaz

**Slaytta:**

| Sınıfta ne oluyor? | Sistem ne yapıyor? |
|---|---|
| 10 dakikadır boş | Işığı kapatır |
| 15 dakikadır boş | Klimayı da kapatır |
| 40 kişilik sınıfta 30 kişi var | Klimayı 3. kademeye, 23 °C'ye alır |
| IoT yok, 15 dakikadır boş | Görevliye Telegram'dan görev gönderir |
| **Kamera sustu, sayı bilinmiyor** | **Hiçbir şeyi kapatmaz** |

- Küçük yazı: Bütün süreler ve kademeler yönetim panelinden değişir

**Konuşma notu (40 sn):**

> Kişi sayısı geldi, şimdi karar vermek gerekiyor. Sistem 5 saniyede bir her sınıfa bakıyor. Boşsa önce ışığı, biraz sonra klimayı kapatıyor; doluysa klimayı kalabalığa göre ayarlıyor. Sınıfta akıllı cihaz yoksa aynı karar görevliye mesaj olarak gidiyor. En önemli satır sonuncusu: kamera susarsa sistem sınıfı boş saymıyor, hiçbir şeye dokunmuyor. Burada bilerek yapay zekâ kullanmadık. Kurallar açık, her kapatmanın nedeni kayıtta yazıyor ve her kuralı ayrı ayrı test edebiliyoruz.

## Slayt 2 · Sınıf, sınav başlamadan hazır

**Slaytta:**

- Örnek: A101, 80 kişilik sınıf, 72 kişilik sınav, dışarısı 32 °C
- Yan yana üç parça ve toplam:

| Temel | Sıcak hava | Kalabalık | Toplam | Sınav |
|---|---|---|---|---|
| 10 dk | + 20 dk | + 9 dk | = 39 dk | × 1,5 = **58,5 dk** |

- Büyük yazı: **09:30 sınavı için klima 08:31'de açılır**
- Görsel: `docs/images/on-sogutma.jpg`

**Konuşma notu (40 sn):**

> Yazın sınava girdiğinizde sınıf hâlâ sıcaksa klima geç açılmış demektir. Biz ne kadar erken açılacağını hesaplıyoruz. 10 dakika temel süre var. Dışarısı 24 derecenin üstüne çıktıkça süre uzuyor, beklenen kişi sayısı arttıkça da uzuyor. Sınavsa bir buçukla çarpıyoruz. Bu örnekte klima sınavdan yaklaşık bir saat önce açılıyor. Hava tahmini internetten, kişi sayısı ders programından geliyor. Ders iptal edilirse klima hiç açılmıyor. Kışın aynı hesap ısıtma için çalışıyor.

**Canlı demoda yok:** demo kısa kalsın diye yalnızca bu slaytta anlatılıyor. Jüri görmek isterse: Yönetim → Ön soğutma, "Elle dış sıcaklık" alanına 35 yazıp kaydedin; A101 sınavının süresi uzar. Sonra alanı boşaltıp yeniden kaydedin.

## Slayt 3 · Tasarrufu varsayımlarıyla birlikte gösteriyoruz

**Slaytta:**

- Örnek: B204'te son ders 15:20'de bitti, kimse gelmedi

| | Sistem kapattı | Yoksa kapanacağı saat | Önlenen |
|---|---|---|---|
| Işık, 400 W | 15:30 | 18:00 | 1,0 kWh |
| Klima, 2.500 W | 15:35 | 18:00 | 6,0 kWh |

- Büyük yazı: **Tek sınıf, tek öğleden sonra: 7 kWh · 42 TL · 3,3 kg CO₂**
- Küçük yazı: Cihaz güçleri ve 18:00 varsayımdır · Fiyat: EPDK · Emisyon: Enerji Bakanlığı

**Konuşma notu (40 sn):**

> Son ders 15:20'de bitti, kimse ışığı kapatmadı. Sistem olmasaydı görevlinin bina kapanırken, saat altıda kapatacağını varsayıyoruz. Aradaki süreyi cihazın gücüyle çarpınca bu tek sınıfta 7 kilovatsaat çıkıyor. Lirayı EPDK tarifesiyle, karbonu Enerji Bakanlığı'nın yayımladığı katsayıyla hesaplıyoruz. Bu bir ölçüm değil, hesap; o yüzden kullandığımız her varsayım enerji sayfasında sonucun hemen altında yazıyor. Okul kendi cihaz gücünü ve tarifesini panelden girince sonuç ona göre değişiyor.

**Slayttan önce yapın:** Yönetim → Enerji varsayımları sayfasına fiyat için **5,93**, emisyon için **0,474** girin. Yeni kurulumda 3 ve 0,44 yer tutucuları durur; panel ile slayt farklı görünmesin. `python -m app.demo` bu iki değeri silmez.

## Jüri sorabilir

**Neden yapay zekâyla karar vermiyorsunuz?**
Yapay zekâyı saymak için kullanıyoruz, karar için değil. Işık neden kapandı diye sorulduğunda tek cümlelik bir cevap olmalı. Öğrenen bir model için aylarca veri de gerekirdi; bizde beklenen kişi sayısı doğrudan ders programından geliyor.

**Ders sürerken ışığı kapatırsa?**
Kapatması için sınıfın 10 dakika boyunca kesintisiz boş sayılması gerekir. Tek kişi görünmesi süreyi sıfırlar. Yine de kapanırsa ışık panelden açılır; yeniden açılan ışık için bekleme baştan başlar, hemen geri kapanmaz.

**Işığı neden kendisi açmıyor?**
Bilerek. Işığı giren kişi açıyor, sistem yalnızca unutulanı kapatıyor. Klima ise dersten önce kendiliğinden açılıyor.

**10 ve 15 dakika, 23 derece nereden geldi?**
Bizim başlangıç değerlerimiz, ölçümle bulunmuş değiller. Kodda sabit durmuyorlar; okul panelden değiştiriyor ve sistem yeniden başlatılmadan birkaç saniye içinde yeni değere geçiyor.

**Hava durumu servisi ya da cihaz bağlantısı koparsa?**
Hava tahmini gelmezse son tahmin kullanılır; hiç yoksa süre sıcaklık eki olmadan hesaplanır. Cihaz bağlantısı koparsa sistem kendisi yeniden bağlanır ve kopukken verilmiş eski komutu sonradan uygulamaz.

**Saat 18:00 nereden geliyor?**
Varsayım. Okulun görevlisi ışıkları 16:30'da kapatıyorsa tasarruf daha az, gece açık kalıyorsa daha çok olur. Panelden değişiyor.

**Klima sürekli 2.500 W çeker mi?**
Hayır. Hedef sıcaklığa gelince daha az çeker, bu yüzden klima sayımız üst sınıra yakındır. Gerçek tüketim için akıllı priz gerekir; yol haritamızda var.

**Ön soğutmanın harcadığı enerjiyi düştünüz mü?**
Hayır. Panel yalnızca boş sınıfta önlenen süreyi sayıyor. Ön soğutma tasarruf için değil, konfor için.

**Yılda ne kadar tasarruf eder?**
Bilmiyoruz, çünkü gerçek bir okulda ölçmedik. Örnekteki gibi bir öğleden sonra sınıf başına yaklaşık 7 kWh; kaç sınıfta kaç kez yaşandığını okulun kendi verisi gösterir. Sistem bunu kendisi kaydediyor.

**5,93 TL bizim okulun fiyatı mı?**
Kamu ve özel hizmetler grubunun alçak gerilim tarifesi, vergiler hariç. Orta gerilimden bağlanan ya da serbest piyasadan alan büyük kampüslerde farklıdır.

**Bunu test ettiniz mi?**
Karar, kademe ve ön soğutma kuralları için 84 otomatik test var, hepsi geçiyor. Zinciri telefonla canlı da denedik. Cihazlar simüle, mesajlar gerçek MQTT.

## Söylemeyin

- "Bir haftada 256 kWh tasarruf ettik": Enerji sayfasındaki ve ana ekrandaki geçmiş demo için üretildi
- "Yapay zekâ karar veriyor": yapay zekâ sayıyor, kararı kurallar veriyor
- "Tasarrufu ölçtük": hesapladık
- "Sınavda klima her zaman bir kademe güçlü çalışır": kalabalık sınıf zaten en üst kademedeyse değişmez

## Sayıların kaynağı

| Sayı | Nereden |
|---|---|
| 10 dk, 15 dk, kademeler | `backend/app/settings_catalog.py` varsayılanları. `python -m app.demo` bekleme sürelerini 15, 30 ve 35 saniyeye indirir |
| 30/40 kişi → kademe 3, 23 °C | `tiers.py`: %75 doluluk; 3. kademe %67'den başlar |
| 10 + 20 + 9 = 39 dk, × 1,5 = 58,5 dk | `plan_precool(32 °C, 72 kişi, kapasite 80, sınav)`. Sıcaklık eki: 24 °C'nin üstündeki 8 derece, 2 derecede 5 dk |
| 1,0 ve 6,0 kWh, toplam 7,0 | `energy.py`: 2 sa 30 dk × 0,4 kW ve 2 sa 25 dk × 2,5 kW. Güçler demo değeri, ölçülmedi |
| 42 TL | 7,04 kWh × 5,93 TL. Fiyat: [EPDK tarife tablosu](https://www.epdk.gov.tr/Detay/DownloadDocument?id=pI%2BXZjfJIU0%3D), 4 Nisan 2026, alçak gerilim, kamu ve özel hizmetler, günde 30 kWh üstü: 3,4547 enerji + 2,4794 dağıtım, vergiler hariç |
| 3,3 kg CO₂ | 7,04 kWh × 0,474. Katsayı: [Enerji ve Tabii Kaynaklar Bakanlığı bilgi formu](https://enerji.gov.tr//Media/Dizin/EVCED/tr/ÇevreVeİklim/İklimDeğişikliği/EmisyonFaktorleri/2022_Uretim_Tuketim_EF.pdf), dağıtım hattından bağlı tüketim noktası, 2022 verisi, 06.12.2024'te yayımlandı. Daha yeni yılı bulamadık |
| 84 test | `python -m pytest tests/test_decision.py tests/test_tiers.py tests/test_precool.py` |
