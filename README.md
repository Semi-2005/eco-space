# EcoSpace
![CampusHack 2026 Birincilik](https://img.shields.io/badge/CampusHack_2026-Birincilik-gold)

> 🏆 **CampusHack 2026 birincisi.** EcoSpace, MCBÜ Veri Topluluğu'nun 18–20 Aralık 2026'da düzenlediği 48 saatlik CampusHack hackathonunda Outliers takımı (Yiğithan Erken, Emir Özer ve Semi Kazar) tarafından geliştirildi ve birincilik ödülü aldı.

**Boş sınıfa enerji harcatmayan sistem.**

EcoSpace sınıfta kaç kişi olduğunu sayar; kimse yoksa ışığı ve klimayı kapatır, ders yaklaşıyorsa sınıfı hava durumuna göre önceden hazırlar. Önlediği tüketimi de kWh, TL ve CO₂ olarak gösterir.

Outliers takımı, CampusHack 2026

![Sınıflar ekranı: ışığı kapanan sınıfın kartı kararır](docs/images/siniflar.jpg)

## Sorun

- **Boş sınıfta enerji harcanıyor:** ışık ve klima açık kalıyor; görevli bunu ancak sınıf sınıf dolaşarak fark ediyor.
- Ders ya da sınav başladığında sınıf hâlâ sıcak (ya da soğuk) oluyor.
- Klima, içeride 3 kişi de olsa 80 kişi de olsa aynı ayarda çalışıyor.
- Öğrenci boş sınıf ararken zaman kaybediyor.

## Enerji tasarrufu

Örnek: B204'te son ders 15:20'de bitti ve kimse gelmedi. Sistem olmasaydı ışık ve klima, bina 18:00'de kapanana kadar açık kalacaktı.

| | Sistem kapattı | Önlenen süre | Önlenen tüketim |
|---|---|---|---|
| Işık, 400 W | 15:30 | 2 sa 30 dk | 1,0 kWh |
| Klima, 2.500 W | 15:35 | 2 sa 25 dk | 6,0 kWh |
| **Tek sınıf, tek öğleden sonra** | | | **7 kWh, 42 TL, 3,3 kg CO₂** |

Bir okul kendi rakamını bu örnekten çıkarabilir: 7 kWh × sınıf sayısı × bunun haftada kaç kez yaşandığı.

![Enerji paneli: sınıf sınıf önlenen kWh, TL ve CO₂ (demo için üretilmiş örnek veriyle)](docs/images/enerji.jpg)

- **Ölçülebilir:** sistem kapattığı her cihazı kaydeder; panel bunları sınıf sınıf kWh, TL ve CO₂ olarak toplar.
- **Eski binada da işe yarar:** akıllı cihaz yoksa görevliye Telegram'dan "kapat" görevi gider. Bu sınıflar tasarruf hesabına katılmaz.
- **Konfordan kısmaz:** klima, dolu sınıfta kalabalığa göre ayarlanır ve dersten önce açılır. Kamera susarsa hiçbir şey kapatılmaz.

### Nasıl hesaplanıyor

```
kWh = önlenen süre × cihaz gücü
TL  = kWh × birim fiyat
CO₂ = kWh × şebeke emisyon faktörü
```

Bu bir **hesaptır, ölçüm değildir**; varsayımların hepsi enerji sayfasında sonucun altında yazar ve yönetim panelinden değişir.

- **Birim fiyat, 5,93 TL/kWh:** [EPDK tarifesi](https://www.epdk.gov.tr/Detay/DownloadDocument?id=pI%2BXZjfJIU0%3D), 4 Nisan 2026, kamu ve özel hizmetler, alçak gerilim, günde 30 kWh üstü, vergiler hariç.
- **Emisyon faktörü, 0,474 kg CO₂/kWh:** [Enerji ve Tabii Kaynaklar Bakanlığı](https://enerji.gov.tr//Media/Dizin/EVCED/tr/ÇevreVeİklim/İklimDeğişikliği/EmisyonFaktorleri/2022_Uretim_Tuketim_EF.pdf), dağıtım hattına bağlı tüketici, 2022 verisi.
- **Cihaz güçleri ve 18:00** bizim varsayımımız. Klima sürekli tam güç çekmediği için sonuç üst sınıra yakındır.
- Elle kapatılan cihazlar sayılmaz; dersten önce açılan klimanın harcadığı enerji de düşülmez.

Yeni kurulumda fiyat ve emisyon için 3 ve 0,44 yer tutucuları durur; ilk iş olarak Yönetim → Enerji varsayımları sayfasından yukarıdaki değerleri girin.

## Nasıl çalışıyor

1. Sınıftaki kamera (prototipte bir telefon) 2 saniyede bir kare gönderir. Kare bellekte sayılır ve hemen bırakılır; geriye yalnızca **kişi sayısı** kalır.
2. Karar motoru bu sayıyı ders programı ve hava tahminiyle birlikte değerlendirir.
3. Sınıfta **IoT varsa** cihaza doğrudan komut gider. **Yoksa** görevliye Telegram'dan görev gider: "C302 15 dakikadır boş. Işık ve klima açıksa kapatın."

| Özellik | Ne yapar |
|---|---|
| Enerji paneli | Önlenen kWh, TL ve CO₂, sınıf sınıf; hesapta kullanılan bütün varsayımlar aynı sayfada. Ana ekranda bu ayın TL karşılığı |
| Boş sınıfı kapatma | Işık ve klima için ayrı bekleme süreleri. Kamera susarsa sayı "bilinmiyor" olur ve hiçbir şey kapatılmaz |
| Kademeli klima | Kademe ve hedef sıcaklık, sınıfın doluluk yüzdesine göre ayarlanır |
| Ön soğutma ve ısıtma | Klima dersten önce açılır; süre dış sıcaklığa ve beklenen kişi sayısına göre hesaplanır. İptal edilen ders için açılmaz |
| Sınav modu | Sınavdan önce daha erken ve bir kademe güçlü hazırlık |
| Telegram botu | Görevliye "Yapıldı" butonlu görev, yöneticiye uyarı, öğrenciye `/bos` ile boş sınıf sorgusu |
| Haftalık rapor | Yöneticiye Telegram'dan: önlenen tüketim ve en çok boş kalan sınıflar. Günü ve saati panelden seçilir, `/rapor` ile hemen istenir |
| Boş sınıf bulucu | Şu an boş olan ve seçilen süre boyunca dersi başlamayacak sınıflar |
| Okul ve ofis | Tek ayarla panelin ve Telegram botunun dili değişir: sınıf ve ders yerine oda ve toplantı, B204 yerine Toplantı Salonu. Kurallar ve ölçümler aynı kalır |
| Yönetim paneli | Bütün eşikler, sınıflar, dersler ve sınavlar; değişiklik yeniden başlatmadan uygulanır |
| Dil ve görünüm | Türkçe ve İngilizce, açık ve koyu tema, telefon ve bilgisayar |

![Ön soğutma planı: klimanın kaçta ve neden açılacağı](docs/images/on-sogutma.jpg)

Görüntülerdeki veriler demo için üretilmiş örnek verilerdir.

## Mimari

```mermaid
flowchart LR
    phone["Kamera<br/>(telefon tarayıcısı)"] -- "kare, HTTPS" --> vision["vision<br/>YOLO, :8001"]
    vision -- "yalnızca sayı ve zaman" --> backend["backend<br/>FastAPI, :8000"]
    meteo["Open-Meteo"] -- "saatlik tahmin" --> backend
    backend <--> db[("SQLite")]
    backend -- "komut (set)" --> mqtt{{"MQTT<br/>Mosquitto"}}
    mqtt -- "durum (state)" --> backend
    mqtt <--> devices["Işık ve klima<br/>(simülatör)"]
    backend <--> telegram["Telegram botu"]
    panel["Panel<br/>React, :5173"] <--> backend
```

| Klasör | İçerik |
|---|---|
| [`vision/`](vision/README.md) | Kareden kişi sayımı: Ultralytics YOLO (nano model), FastAPI |
| [`backend/`](backend/README.md) | API, karar motoru, ön soğutma, enerji hesabı, Telegram botu |
| `simulator/` | MQTT üzerinden çalışan sanal ışık ve klimalar |
| [`frontend/`](frontend/README.md) | Panel ve telefonun kamera sayfası: React, Vite, TypeScript |
| `site/` | Tanıtım sitesi; `site/index.html` çift tıklanınca açılır |
| [`docs/contracts.md`](docs/contracts.md) | Servisler arasındaki arayüz sözleşmeleri |

## Tasarım kararları

| Karar | Neden | Kanıt / sonuç |
|---|---|---|
| **Yapay zekâ sayar, kararı açık kurallar verir** | Her kapatmanın tek cümlelik bir nedeni olmalı; öğrenen bir model aylarca veri isterdi | Her kapatma gerekçesiyle veritabanına, diğer komutlar sunucu günlüğüne yazılır |
| **Sistem ışığı kendisi açmaz** | Açma kararı insanda kalsın; sistem yalnızca unutulanı kapatır | Bilinçli tasarım kararı, otomatik testle korunuyor |
| **Kamera kesilip dönünce bekleme baştan başlar** | Kesinti süresi boş sayılıyor, ışık hemen kapanıyordu | Çalışan sistemde denendi ve düzeltildi |
| **Bekleme, sınıfın boşaldığı ya da cihazın açıldığı andan sayılır** (hangisi sonraysa) | Uzun süredir boş sınıfta elle açılan ışık birkaç saniyede geri kapanıyordu | Otomatik testle doğrulandı |
| **Hava tahmini anahtarsız Open-Meteo'dan gelir; servis düşerse son tahmin kullanılır** | Dışarıya yalnızca konum gider; kararların tek dış bağımlılığı sistemi durdurmasın | Otomatik testlerde servis kapalıyken sistem durmadı, eldeki tahminle sürdü; servis açılınca tahmin kendiliğinden yenilendi |
| **Karar motoru saf bir fonksiyon:** durum, ayarlar ve saat girer, eylemler çıkar | Veritabanına ve ağa dokunmadığı için her kural tek tek doğrulanabilir | Karar, kademe ve ön soğutma için 92 otomatik test |
| **Kodda sabit eşik yok** | Her binanın süresi, kademesi ve tarifesi farklı | Hepsi veritabanında durur, yönetim panelinden değişir |
| **Cihazlar simüle, protokol gerçek** | Gerçek cihaza geçerken sistemin geri kalanı değişmesin | Geçişte yalnızca simülatörün yerine röle ya da akıllı priz köprüsü gelir |

## Kurulum

Gerekenler: Python 3.12, Node.js 22.12 veya üstü, Docker (MQTT broker için).

Komutlar repo kökünden çalıştırılır.

**1. Ayar dosyası.** Kopyaladıktan sonra `.env` içindeki `ADMIN_PASSWORD` satırına bir şifre yazın; boş kalırsa yönetim paneline girilemez. Telegram satırları isteğe bağlıdır.

```bash
cp .env.example .env
```

**2. Backend ve simülatör paketleri**

```bash
python3.12 -m venv .venv
```

```bash
.venv/bin/pip install -r backend/requirements.txt -r simulator/requirements.txt
```

**3. Arayüz paketleri**

```bash
npm --prefix frontend install
```

**4. Kişi sayımı (vision).** NVIDIA ekran kartlı Windows için [vision/README.md](vision/README.md) adımlarını izleyin. Mac'te ya da NVIDIA'sız Linux'ta:

```bash
python3.12 -m venv vision/.venv
```

```bash
grep -vE '^(--extra-index-url|torch)' vision/requirements.txt | vision/.venv/bin/pip install torch torchvision -r /dev/stdin
```

Windows'ta `.venv/bin/` yerine `.venv\Scripts\` yazın.

## Çalıştırma

**Windows'ta tek adım:** `demo-baslat.cmd` dosyasına çift tıklayın. Bütün servisleri ve telefon tünelini açar, demo verisini kurar, çökeni yeniden başlatır; **var olan sınıf ve ders verisini siler** (ayrıntı: [docs/demo-akisi.md](docs/demo-akisi.md)). Elle başlatmak için:

Her biri ayrı terminalde, sırayla:

```bash
docker compose up -d
```

```bash
cd backend && ../.venv/bin/python -m uvicorn app.main:app --port 8000
```

```bash
.venv/bin/python simulator/sim.py
```

```bash
cd vision && .venv/bin/python -m uvicorn app.main:app --port 8001
```

```bash
npm --prefix frontend run dev
```

Panel `http://localhost:5173` adresinde açılır. İlk açılışta sınıf yoktur; demo gününü yükleyin:

```bash
cd backend && ../.venv/bin/python -m app.demo
```

Bu komut sınıfları, dersleri ve geçmişi silip demoyu başlangıç hâline getirir, her provadan önce yeniden çalıştırılabilir. Kamerası olmayan sınıflara örnek sayım göndermek için `python -m app.demo --canli` (ayrıntı: [backend/README.md](backend/README.md)). Demoyu ofis olarak kurmak için `python -m app.demo --ofis`, sunumdaki akış için `python -m app.demo --sahne` ([docs/demo-akisi.md](docs/demo-akisi.md)).

**Telefonu kamera olarak kullanma:** telefon tarayıcısı kamerayı yalnızca HTTPS'te açar. `vision/tunnel.py` bir Cloudflare tüneli açar ve telefonla okutulacak QR kodu basar (ayrıntı: [vision/README.md](vision/README.md)).

## Testler

```bash
cd backend && ../.venv/bin/python -m pytest
```

```bash
cd simulator && ../.venv/bin/python -m pytest
```

```bash
cd vision && .venv/bin/python -m pytest
```

```bash
npm --prefix frontend run build
```

Testler geçici bir veritabanı kullanır; ekran kartı, broker ve internet gerektirmez.

**Sayım doğruluğu:** Hackathon salonunda telefonla çekilen 54 karede 51'i tam doğru sayıldı (%94), hata en fazla 1 kişiydi ve dolu bir oda hiç boş sanılmadı. Karelerde en fazla 3 kişi vardı; kalabalık sınıf henüz ölçülmedi.

## Gizlilik

- **Yüz tanıma, kimlik tespiti ve takip yok.** Sistem yalnızca kaç kişi olduğunu bilir.
- **Kareler diske yazılmaz.** Bellekte sayılır ve bırakılır; veritabanında sınıf kodu, sayı ve zaman durur. Web çatısının büyük dosyaları geçici olarak diske yazma davranışı da kapatıldı.
- **Ölçtük:** çalışan servise 150 kare (367 MB) gönderildi; servis diske toplam 9 KB yazdı ve yeni dosya oluşmadı. Otomatik test de bunu denetler.
- **Prototipin sınırı:** tünel açıkken kareler telefondan bilgisayara Cloudflare üzerinden gelir. Saklanmazlar ama ağdan geçerler. Gerçek kurulumda kamera ve sayım aynı yerel ağda olur ya da sayım kamera cihazında yapılır.
- Hava durumu için dışarıya yalnızca kampüsün konumu gider. Şifre ve bot anahtarı `.env` dosyasındadır, repoya girmez.

## Ölçeklenebilirlik

- **Sınıf başına yük çok küçük:** backend'e görüntü değil, 2 saniyede bir yaklaşık 60 baytlık bir sayı mesajı gider. 100 sınıf, saniyede 50 küçük istek demektir.
- **Darboğaz kişi sayımıdır, o da ayrı servistir.** Kamera sayfasının gönderdiği boyuttaki bir kare RTX 4060'ta yaklaşık 12 ms, ekran kartı olmadan i7-13700HX işlemcide 24 ms sürüyor. Buna göre tek dizüstü, 2 saniyede bir kareyle ekran kartıyla yaklaşık 170, yalnızca işlemciyle yaklaşık 80 sınıfı sayabilir. Bu bir hesaptır, yük testi yapılmadı.
- **Sonraki adım cihaz üstü sayım:** sayımı kameranın yanındaki küçük bir bilgisayar yaparsa merkezdeki ekran kartı gerekmez. Arayüz değişmez, backend yine yalnızca sayı alır.
- **MQTT** çok sayıda cihaz için tasarlanmış hafif bir protokoldür; yeni sınıf, yeni bir konu adı demektir.
- **Veritabanı:** SQLAlchemy kullanıldığı için SQLite'tan PostgreSQL'e geçilebilir; SQLite'a özgü tek bir sorgunun uyarlanması gerekir.

## Bilinen sınırlar ve yol haritası

- Işık ve klimalar simüle. Sırada gerçek röle, akıllı priz ve sıcaklık sensörü var.
- MQTT broker'ı şifresiz ve yalnızca aynı makineden erişilir. Gerçek cihazlardan önce kimlik doğrulama eklenmeli.
- Panelin izleme sayfaları ve ışık düğmesi girişsiz açıktır; yalnızca yönetim bölümü şifrelidir.
- Eski sayımlar silinmiyor; sürekli kullanımda bir saklama süresi gerekir.
- Planlananlar: cihaz üstü sayım, açık pencere ve unutulan cihaz tespiti.

