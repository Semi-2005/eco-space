# vision: kişi sayım servisi

Kamera karesini bellekte işler ve yalnızca kişi sayısını üretir. Kareler diske yazılmaz.
Arayüz sözleşmesi: [docs/contracts.md](../docs/contracts.md)

## Kurulum (Windows, Python 3.12, NVIDIA GPU)

Komutlar `vision/` klasöründen çalıştırılır.

```powershell
py -3.12 -m venv .venv
```

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```

Model ağırlığı (`models/yolo26n.pt`) ilk çalıştırmada kendiliğinden iner.

## Çalıştırma

Örnek karede kişi say:

```powershell
.venv\Scripts\python -m eval.count_image
```

Servisi başlat:

```powershell
.venv\Scripts\python -m uvicorn app.main:app --port 8001
```

`http://localhost:8001/health` adresinde `device` değeri `cuda:0` olmalı. `cpu` görünüyorsa PyTorch'un CUDA sürümü kurulmamıştır.

Servis çalışırken bir kare gönder:

```powershell
curl.exe -F "room_id=B204" -F "image=@..\data\foto.jpg" http://localhost:8001/frame
```

Sayı `BACKEND_URL` adresindeki backend'e iletilir (`.env`, varsayılan `http://localhost:8000`). Backend kapalıysa sayım sürer, yalnızca log'a uyarı düşer.

## Doğruluk

Hackathon salonunda telefonla çekilen 54 karede elle sayım ile karşılaştırıldı (2026-12-19, hazır YOLO26n ağırlıkları, kareler tek tek, yumuşatma kapalı):

| | İlk ölçüm | Çift kutu elendikten sonra |
|---|---|---|
| Tam doğru | 51/54 (%94) | 53/54 (%98) |
| Ortalama mutlak hata | 0,06 kişi | 0,02 kişi |
| Dolu kareyi boş sanma | 0 | 0 |

- İlk ölçümdeki iki hata aynı kişiyi iki kez saymaktı (üst gövde ve tüm vücut). `app/detector.py` artık bunu eliyor. Kalan hata, öndekinin neredeyse tamamen kapattığı bir kişi.
- **Sınırlar:** Çift kutu düzeltmesi aynı fotoğraflara bakılarak yapıldı, bu yüzden tarafsız sonuç %94'tür. Karelerde aynı salon, en fazla 3 kişi ve yalnızca 3 boş oda var; kalabalık sınıftaki doğruluk ölçülmedi.

Tekrarlamak için fotoğrafları gerçek kişi sayısını adında taşıyan klasörlere koyun (`data/eval/0`, `data/eval/1`, …; commit'lenmez):

```powershell
.venv\Scripts\python -m eval.evaluate
```

## Hız

Kamera sayfasının gönderdiği boyutta (1280 piksel, yaklaşık 140 KB) 54 kare, JPEG çözme ve sayma birlikte, ağ süresi hariç (2026-12-19):

| | Kare başına (ortanca) | 2 saniyede bir kareyle |
|---|---|---|
| RTX 4060 Laptop | 11,5 ms | yaklaşık 170 sınıf |
| i7-13700HX, ekran kartı yok | 23,9 ms | yaklaşık 80 sınıf |

Sınıf sayıları hesaptır, yük testi yapılmadı. Model 2,6 milyon parametre, ekran kartında yaklaşık 90 MB yer kaplıyor. Doğruluk iki durumda da aynı (53/54).

## Yumuşatma

Yanıttaki `raw` yalnızca o karedeki sayıdır. `count`, sınıfın son 5 karesinin ortancasıdır; backend'e de bu gider. Tek bir hatalı kare sayıyı değiştirmez, gerçek değişim yaklaşık 3 karede (6 saniye) yansır. 15 saniyeden eski kareler hesaba katılmaz.

Sayı hâlâ çok oynuyorsa `.env` içinde pencereyi büyütün. Pencere 7'den büyükse süreyi de uzatın (kare aralığı 2 saniye):

```
SMOOTHING_WINDOW=9
SMOOTHING_MAX_AGE_SEC=20
```

## Telefonla kullanım (Cloudflare Tunnel)

Telefon tarayıcısı kamerayı yalnızca HTTPS'te açar. Önce cloudflared'ı bir kez kurun:

```powershell
winget install --id Cloudflare.cloudflared
```

Backend, vision ve arayüz (`frontend/` içinde `npm run dev`) çalışırken:

```powershell
.venv\Scripts\python tunnel.py
```

Çıkan QR kodu telefonla okutun, "Sayımı başlat"a basıp kameraya izin verin. Başka sınıf ya da port için `--room B205 --port 5174`.

- Adres her açılışta değişir. Adresi bilen herkes paneli açabilir; işiniz bitince Ctrl+C ile kapatın.
- Portta EcoSpace dışında bir uygulama varsa betik tüneli açmaz.
- Kampüs ağı cloudflared'ın varsayılan QUIC (UDP) bağlantısını engelliyor; betik bu yüzden TCP (`http2`) kullanır. O da engellenirse telefonun hotspot'una geçin.

## Test

GPU ve backend gerekmez:

```powershell
.venv\Scripts\python -m pytest
```

## Gizlilik

- Kare bellekte çözülür, sayılır ve bırakılır. Backend'e yalnızca sınıf kodu, sayı ve zaman gider.
- FastAPI'nin form okuyucusu 1 MB'tan büyük dosyaları varsayılan olarak geçici dosyaya, yani diske yazar. `app/privacy.py` bunu kapatır ve istek boyutunu 10 MB ile sınırlar.
- `tests/test_frame.py`, büyük bir kare işlenirken hiçbir dosyanın yazılmak üzere açılmadığını denetler.
- Çalışan serviste de ölçüldü (2026-12-19): 150 kare, toplam 367 MB gönderildi; süreç toplam 9 KB yazdı ve yeni dosya oluşmadı.
- **Tünel açıkken** kareler telefondan bu bilgisayara Cloudflare üzerinden, HTTPS ile gelir. Saklamıyoruz ama ağdan geçiyorlar. Gerçek kurulumda kamera ve servis aynı yerel ağda olur ya da sayım kamera cihazında yapılır.
