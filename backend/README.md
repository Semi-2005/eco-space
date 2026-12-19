# backend

FastAPI + SQLite (SQLAlchemy). Port `8000`.

## Kurulum

Repo kökündeki sanal ortamda:

```bash
pip install -r backend/requirements.txt
```

Ayarlar repo kökündeki `.env` dosyasından okunur (şablon: `.env.example`). `.env` yoksa varsayılanlar kullanılır; veritabanı `data/ecospace.db` olarak oluşur.

## Çalıştırma

`backend/` klasöründen:

```bash
uvicorn app.main:app --reload --port 8000
```

- Sağlık kontrolü: `GET http://localhost:8000/api/health`
- OpenAPI şeması (frontend tipleri buradan üretilir): `http://localhost:8000/openapi.json`

Tablolar uygulama açılırken oluşturulur (yoksa).

## Testler

`backend/` klasöründen:

```bash
python -m pytest
```

Testler geçici bir SQLite dosyası kullanır; `data/ecospace.db` dosyasına dokunmaz.

## Modeller

| Model | Tablo | Ne tutar |
|---|---|---|
| `Room` | `rooms` | Sınıf: `id` (örn. `B204`), kapasite, IoT var mı |
| `Device` | `devices` | Sınıfın ışığı ya da kliması, gücü ve MQTT'den gelen son durumu |
| `OccupancyReading` | `occupancy_readings` | Vision'dan gelen kişi sayısı ve zamanı |
| `Schedule` | `schedule` | Ders ya da sınav, beklenen kişi sayısı, iptal durumu |
| `Setting` | `settings` | Karar motorunun tüm eşikleri, anahtar → JSON değer |
| `Task` | `tasks` | IoT'siz sınıf için görevliye verilen görev |

Zamanlar UTC saklanır: saat dilimi olmayan bir `datetime` kaydedilmek istenirse hata verilir.
