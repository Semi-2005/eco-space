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

Sırasıyla: broker (yukarıda), demo verisi, backend, simülatör.

`backend/` klasöründen demo sınıflarını yükleyip backend'i başlatın:

```bash
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

`python -m app.seed --reset` sınıfları ve sayımları silip baştan yükler. Varsayılan ayarlar uygulama her açıldığında da eklenir (yalnızca eksik olanlar).

Başka bir terminalde, repo kökünden simülatörü başlatın:

```bash
python simulator/sim.py
```

Simülatör B204, B205 ve A101 için birer ışık ve klima taklit eder; cihazlar açık başlar. Simülatörü yeniden başlatmak demo için cihazları sıfırlar.

- Sağlık kontrolü: `GET http://localhost:8000/api/health` (`mqtt`: broker'a bağlı mı)
- OpenAPI şeması (frontend tipleri buradan üretilir): `http://localhost:8000/openapi.json`

Tablolar uygulama açılırken oluşturulur (yoksa). Broker kapalıysa backend yine çalışır ve arka planda yeniden bağlanmayı dener.

## Uç noktalar

| Uç | Ne yapar |
|---|---|
| `POST /api/occupancy` | Vision'dan kişi sayısı alır. `204`; sınıf kayıtlı değilse `404` |
| `GET /api/rooms` | Sınıflar, anlık sayı ve cihazların bildirdiği son durum. Sayı `occupancy_stale_sec` saniyeden eskiyse `null` |

Biçimler: `docs/contracts.md` (2 ve 4).

## Karar döngüsü

Backend `DECISION_INTERVAL_SEC` (varsayılan 5) saniyede bir her sınıfın durumunu toplar ve `app/engine/decision.py` içindeki `decide` ile eylemleri bulur. Eylemler MQTT `set` konusuna gönderilir. Aynı komut, cihaz yanıt vermezse en erken 30 saniye sonra yeniden gönderilir.

Şu anki kural: sınıf `light_off_after_min` dakika kesintisiz boşsa ve ışık açıksa ışık kapatılır. Sayı bilinmiyorsa (kare gelmiyor) hiçbir şey kapatılmaz. IoT'siz sınıflara cihaz komutu gitmez.

Ayarlar (`settings` tablosu, yönetici panelinden değiştirilecek):

| Anahtar | Varsayılan | Anlamı |
|---|---|---|
| `light_off_after_min` | 10 | Işık için bekleme süresi, dakika (demoda örn. `0.5`) |
| `occupancy_stale_sec` | 30 | Bu süredir sayı gelmiyorsa kişi sayısı "bilinmiyor" |

## Testler

`backend/` klasöründen:

```bash
python -m pytest
```

Testler geçici bir SQLite dosyası kullanır; `data/ecospace.db` dosyasına ve gerçek MQTT broker'a dokunmaz.

Simülatör testleri `simulator/` klasöründen: `python -m pytest`.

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
