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
