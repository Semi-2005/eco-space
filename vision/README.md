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
