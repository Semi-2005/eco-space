# backend

FastAPI + SQLite (SQLAlchemy). Port `8000`.

## Kurulum

Repo kökündeki sanal ortamda:

```bash
pip install -r backend/requirements.txt
```

Ayarlar repo kökündeki `.env` dosyasından okunur (şablon: `.env.example`). `.env` yoksa varsayılanlar kullanılır; veritabanı `data/ecospace.db` olarak oluşur.

## MQTT broker

Repo kökünden:

```bash
docker compose up -d
```

Mosquitto `127.0.0.1:1883` üzerinde, kimlik doğrulamasız çalışır; yalnızca bu makineden erişilir. Yapılandırma: `mosquitto/config/mosquitto.conf`. Retained cihaz durumları bir Docker volume'unda saklanır, broker yeniden başlasa da kaybolmaz.

Docker yoksa Mosquitto'yu kurup varsayılan ayarlarla çalıştırın (`mosquitto -v`); o da 1883 portunda yalnızca yerelden bağlantı kabul eder, ama retained durumları diske yazmaz.

Deneme:

```bash
mosquitto_sub -h 127.0.0.1 -t 'smartclass/#' -v
mosquitto_pub -h 127.0.0.1 -t smartclass/B204/ac/set -m '{"on": true, "tier": 2, "target_c": 24}'
```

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
