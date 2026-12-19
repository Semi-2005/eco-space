# Sunum: görüntü işleme ve gizlilik (Kişi 1)

Üç slayt, yaklaşık 2 dakika. Slaytta az yazı durur, asıl anlatım konuşma notundadır.
Sayıların kaynağı en alttaki tabloda; slayta başka sayı eklemeden önce oraya bakın.

## Slayt 1 · Kamera kişi sayar, kim olduğunu bilmez

**Slaytta:**

- Görsel: `data/sunum/sayim-ornegi.jpg` (yüzler kapalı, üç kişi üç kutu)
- Büyük yazı: **54 fotoğrafın 51'inde tam doğru sayı**
- Küçük yazı: Hata en fazla 1 kişi · Dolu oda hiç boş sanılmadı

**Konuşma notu (40 sn):**

> Sınıfa özel bir sensör takmadık. Bir telefon 2 saniyede bir kare gönderiyor, yapay zekâ modeli karedeki kişileri sayıyor. Bu salonda 54 fotoğraf çekip elle saydık ve modelle karşılaştırdık: 51'inde sayı tam doğru, kalanlarda fark yalnızca bir kişi. Bizim için en önemlisi şu: içinde insan olan hiçbir odayı boş sanmadı. Çünkü asıl kötü hata, ders sürerken ışığı kapatmak olurdu. Tek bir hatalı kare de kararı bozmasın diye son beş karenin ortancasını alıyoruz.

## Slayt 2 · Neden bu model?

**Slaytta:**

| Yöntem | Kişi sayısını verir mi? | Zayıf yanı |
|---|---|---|
| Hareket sensörü | Hayır, yalnızca hareket | Sınavda kıpırdamadan oturanı kaçırabilir |
| CO₂ sensörü | Dolaylı tahmin | Geç tepki verir, havalandırma yanıltır |
| Kapı sayacı | Evet | Kaçırdığı her geçiş gün boyu birikir |
| **Kamera + YOLO nano** | **Evet, her karede yeniden** | Kapanan kişiyi kaçırabilir |

- Büyük yazı: **Kare başına 12 ms · Ekran kartı olmadan 24 ms**

**Konuşma notu (40 sn):**

> Klimayı kişi sayısına göre ayarlamak için "biri var mı" yetmiyor, kaç kişi olduğunu bilmek gerekiyor. Modelin en küçük boyunu, nano'yu seçtik, çünkü tek işimiz insan saymak. Bir kareyi ekran kartında 12, yalnızca işlemcide 24 milisaniyede sayıyor. Yani pahalı bir sunucu gerekmiyor: hesabımıza göre bu dizüstü, ekran kartını hiç kullanmadan yaklaşık 80 sınıfı sayabilir. Sınıf sayısı artınca da sistemin geri kalanı değişmiyor, çünkü sınıftan merkeze görüntü değil, 60 baytlık bir sayı gidiyor.

## Slayt 3 · Hiçbir kareyi saklamıyoruz

**Slaytta:**

- Solda: **367 MB** kare geldi → sağda: diske **9 KB** yazıldı
- Veritabanındaki satırın tamamı: `B204 · 12 kişi · 09:30`
- Yüz tanıma yok · Kimlik yok · Takip yok

**Konuşma notu (40 sn):**

> Sınıfta kamera deyince akla gelen ilk soru gizlilik. Sistemimiz kareyi bellekte sayıyor ve hemen bırakıyor. Bunu söylemekle kalmadık, ölçtük: çalışan sisteme 367 megabayt kare gönderdik, diske yazılan her şey 9 kilobayt, o da işlem kayıtları. Bu sırada bir şey de yakaladık: kullandığımız web kütüphanesi, 1 megabayttan büyük dosyaları biz istemeden geçici olarak diske yazıyordu. Onu kapattık ve tekrar açılmasın diye otomatik test yazdık. Veritabanını açarsanız göreceğiniz yalnızca sınıf, sayı ve saat.

**Demoda göster (isteğe bağlı, 15 sn):** Paneldeki sınıf kartını ya da `http://localhost:8000/api/rooms` yanıtını açın; görüntü alanı olmadığını gösterin.

## Jüri sorabilir

**Kalabalık sınıfta da bu kadar doğru mu?**
Ölçmedik. Testimiz tek salonda, en fazla 3 kişiyle yapıldı. Kalabalıkta arkadakilerin bir kısmı kaçabilir. Bunun için kamera yükseğe konur ve model o sınıfın görüntüleriyle ince ayarlanır; ölçüm aracımız hazır. Boş/dolu kararı bu hatadan az etkilenir, çünkü tek kişi görmek yeter.

**%94 iyi mi, neden %98 demiyorsunuz?**
İlk ölçümde 51/54 doğruydu. Hataların ikisi aynı kişiyi iki kez saymaktı, düzelttik ve aynı fotoğraflarda 53/54 oldu. Ama düzeltmeyi o fotoğraflara bakarak yaptığımız için tarafsız sonuç ilki.

**Görüntü internete çıkıyor mu?**
Bu demoda evet: telefon, kareyi bilgisayarımıza Cloudflare'in şifreli tüneliyle gönderiyor. Biz saklamıyoruz ama ağdan geçiyor. Gerçek kurulumda kamera ve sayım aynı yerel ağda olur ya da sayım kameranın yanındaki küçük bilgisayarda yapılır; o zaman görüntü sınıftan çıkmaz.

**KVKK ne olacak?**
Kayıt ve kimlik yok, ama kamera yine de kamera. Kurulumdan önce okulun KVKK süreci ve sınıfta bilgilendirme gerekir. Daha az veri toplayacak biçimde tasarlamış olmamız bu süreci kolaylaştırır, yerine geçmez.

**Kamera bozulursa ya da önü kapanırsa?**
Kare gelmezse sayı "bilinmiyor" olur, sistem hiçbir şeyi kapatmaz ve yöneticiye Telegram'dan haber verir. Kamera çalışırken önü kapatılırsa sistem sınıfı boş sanar; bunu henüz algılamıyoruz.

**Karanlıkta çalışır mı?**
Denemedik. Işığı giren kişi açıyor, sistem yalnızca kapatıyor; sayım ışık açıkken yapılıyor.

**Yüzlerce sınıfa nasıl çıkar?**
Hesaba göre bir dizüstü ekran kartı 2 saniyede bir kareyle yaklaşık 170 sınıf sayar; yük testi yapmadık. Aralığı 10 saniyeye çıkarmak kapasiteyi beş katına çıkarır. Sonraki adım, sayımı kameranın yanında yapmak: merkeze yalnızca sayı gider, backend hiç değişmez.

**Modeli siz mi eğittiniz?**
Hayır. Hazır YOLO26n ağırlıklarını kullandık; bu salonda yeterliydi. Bizim işimiz ölçmek, çift saymayı düzeltmek, yumuşatma ve gizlilik.

## Söylemeyin

- "Görüntü hiç dışarı çıkmıyor" (tünel açıkken yanlış)
- "%100 doğru" ya da "%98 doğru"
- "Her sınıfta çalışır" (tek salonda denendi)

## Sayıların kaynağı

| Sayı | Nasıl ölçüldü |
|---|---|
| 51/54 (%94), sonra 53/54 | 54 fotoğraf, 0–3 kişi, elle sayımla karşılaştırma: `python -m eval.evaluate` |
| 12 ms ve 24 ms | Kamera sayfasının gönderdiği boyutta (1280 piksel, yaklaşık 140 KB) 54 kare, üçer kez; JPEG çözme ve sayma, ağ süresi hariç. RTX 4060 Laptop ve i7-13700HX, ortanca |
| Yaklaşık 170 ve 80 sınıf | Hesap: 2 saniye ÷ kare süresi. Yük testi değil |
| 367 MB ve 9 KB | Çalışan servise 150 kare gönderildi, sürecin yazdığı toplam bayt ölçüldü |
| 60 bayt | `{"room_id":"B204","count":12,"ts":"…"}` mesajının boyutu |
