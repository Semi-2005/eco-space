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

`python -m app.seed --reset` sınıfları ve sayımları silip baştan yükler. Varsayılan ayarlar uygulama her açıldığında da eklenir (yalnızca eksik olanlar). Dersleri ve geçmişi de olan demo günü için aşağıdaki "Demo günü" bölümüne bakın.

Başka bir terminalde, repo kökünden simülatörü başlatın:

```bash
python simulator/sim.py
```

Simülatör B204, B205 ve A101 için birer ışık ve klima taklit eder; cihazlar açık başlar. Simülatörü yeniden başlatmak demo için cihazları sıfırlar.

- Sağlık kontrolü: `GET http://localhost:8000/api/health` (`mqtt`: broker'a bağlı mı)
- OpenAPI şeması (frontend tipleri buradan üretilir): `http://localhost:8000/openapi.json`

Tablolar uygulama açılırken oluşturulur (yoksa).

## Demo günü

`backend/` klasöründen, her provadan önce tek komut (backend ve simülatör çalışırken de güvenli):

```bash
python -m app.demo
```

Sınıfları, ders programını, sayımları, görevleri ve enerji kayıtlarını **silip** yeniden kurar; elle eklenen sınıf ve dersler de gider. Dersler komutun çalıştığı ana göre yerleşir, demo günün her saatinde aynı durumla başlar:

| Sınıf | Durum |
|---|---|
| B204 | Telefon kamerasıyla canlı sınıf; sıradaki dersi yaklaşık 3 saat sonra |
| B205 | Dersi sürüyor |
| A101 | Yarın 09:30'da sınav (ön soğutma planı) |
| C302 | IoT yok; dersi yeni bitti, sıradaki dersi iptal |

Işık ve klimalar açılır; bekleme süreleri sahneye göre kısalır (ışık 15, klima 30, görev 45 sn). Diğer ayarlar varsayılana döner; birim fiyat, emisyon faktörü, kapanış saati ve uyarı süreleri korunur.

`python -m app.demo --ofis` aynı günü ofis olarak kurar: saatler, kişi sayıları ve kodlar aynı, dersler yerine toplantılar ve oda adları var. Panelden Ofis seçmek de adları çevirir, demoyu sıfırlamaz. Düz komut okula döndürür.

`python -m app.demo --sahne` sunum içindir: sıfırlar, sonra açık kalıp B205, A101 ve C302'ye örnek sayım gönderir. B204 telefonla sayılır; o boşalınca C302 de boşalır ve görevliye görev gider, ayrıca komut gerekmez. Akış: [docs/demo-akisi.md](../docs/demo-akisi.md).

Son 30 günün enerji kayıtları ders programından üretilmiş **örnek veridir, ölçüm değildir**. Enerji panelindeki varsayım metni bunu kendiliğinden yazar; sunumda da söylenmeli.

Kamerası olmayan sınıflar "bilinmiyor" görünmesin diye ayrı bir terminalde örnek sayım gönderilebilir (Ctrl+C ile durur, sıfırlama yapmaz):

```bash
python -m app.demo --canli
```

Varsayılan `B205=26 A101=0`. Görevliye görev düşürmek için `python -m app.demo --canli C302=0`. Telefonla sayılan sınıfı buraya yazmayın, iki kaynak karışır. Durdurulunca yöneticiye `alert_camera_min` dakika sonra "kamera sustu" uyarısı gider.

## Bağlantı kopmaları

- **MQTT:** Broker kapalıysa backend ve simülatör yine çalışır, 1–10 saniyede bir yeniden bağlanmayı dener; bağlanınca cihazlar durumunu yeniden bildirir. Sessizce ölen bağlantı (uyku, Wi-Fi geçişi) en geç yaklaşık 20 saniyede fark edilir (`KEEPALIVE_SEC`). Kopukken verilen komut sonradan uygulanmaz (QoS 0): karar döngüsü gerekiyorsa yeniden gönderir, elle verilen komutta panel "Cihaz yanıt vermedi" der.
- **Hava durumu:** Open-Meteo'ya ulaşılamazsa son tahmin kullanılır, en erken 2 dakika sonra yeniden denenir (ayrıntı: "Hava durumu").

## Uç noktalar

| Uç | Ne yapar |
|---|---|
| `POST /api/occupancy` | Vision'dan kişi sayısı alır. `204`; sınıf kayıtlı değilse `404` |
| `GET /api/rooms` | Sınıflar, anlık sayı ve cihazların bildirdiği son durum. Sayı `occupancy_stale_sec` saniyeden eskiyse `null` |
| `POST /api/auth/login` | Yönetici girişi: `{"password": ...}` → `{"token", "expires_at"}`. Şifre yanlışsa `401`, `ADMIN_PASSWORD` ayarlı değilse `503` |
| `GET /api/auth/check` | Anahtar geçerli mi: `204` ya da `401` |
| `POST /api/rooms` 🔒 | Sınıf ekler, ışık ve klima kayıtlarıyla. `201`; aynı kod varsa `409`. Kod yalnızca harf, rakam, `-`, `_` (MQTT konusunda kullanılır) |
| `PATCH/DELETE /api/rooms/{id}` 🔒 | Ad, kapasite, IoT; silme sayımları, dersleri ve görevleri de siler |
| `GET /api/devices` | Cihazlar, güçleri ve son durumları; `room_id` ile süzülür |
| `PATCH /api/devices/{id}` 🔒 | Cihaz gücü (`{"power_w": 2500}`) |
| `GET /api/venue` | Kullanım yeri; panel açılırken metinlerini buna göre seçer |
| `GET /api/weather` | Şu anki dış sıcaklık, kaynağı ve gökyüzü (üst menüdeki gösterge) |
| `GET /api/precool` | IoT'li sınıfların sıradaki dersi için ön soğutma planı: süre ve parçaları, dış sıcaklık ve kaynağı, kademe, klimanın açılacağı an |
| `GET /api/energy` | Önlenen açık kalma süresi, kWh, TL, CO₂ (sınıf başına ve toplam) ve varsayımların metni; `from`/`to` (varsayılan: bugün, İstanbul) |
| `GET /api/reports/weekly` | Haftalık raporun metni (yönetici girişi ister) |
| `POST /api/rooms/{id}/light` | Işığı elle açar/kapatır (`{"on": true}`). `202`; IoT yoksa `409`, MQTT bağlı değilse `503` |
| `GET /api/settings` | Bütün eşikler: değer, varsayılan, açıklama |
| `PATCH /api/settings` 🔒 | Ayarları birlikte değiştirir, örn. `{"light_off_after_min": 0.5}`. Biri geçersizse hiçbiri kaydedilmez: `422`, `detail.errors` anahtar → Türkçe hata |
| `GET /api/schedule` | Ders programı; `room_id`, `from`, `to` ile süzülür (aralıkla kesişen dersler) |
| `POST /api/schedule` 🔒 | Ders ya da sınav ekler. `201`; sınıf yoksa `404`, bitiş başlangıçtan önceyse `422` |
| `GET/PATCH/DELETE /api/schedule/{id}` | Tek ders (değiştirme ve silme 🔒). `PATCH` yalnızca gönderilen alanları değiştirir; iptal için `{"cancelled": true}` |
| `GET /api/tasks` | Görevliye verilen görevler, en yenisi önce; `status=open\|done`, `room_id` ile süzülür |
| `POST /api/tasks/{id}/done` | Görevi "yapıldı" yapar (Telegram'daki butonun karşılığı); tekrar çağrılırsa değişmez |

Biçimler: `docs/contracts.md` (2 ve 4) ve `/openapi.json`.

🔒 Yönetici girişi gerekir: `Authorization: Bearer <token>` (yoksa ya da süresi dolduysa `401`). Şifre `.env` içindeki `ADMIN_PASSWORD`; boşsa giriş kapalıdır ve bu uçlar kullanılamaz. Anahtar `ADMIN_SESSION_HOURS` (varsayılan 12) saat geçerlidir, sunucu oturum tutmaz; `SECRET_KEY` ya da şifre değişince eski anahtarlar geçersiz olur. Okuma uçları, panelden ışık açma/kapama ve görevi "yapıldı" yapma açıktır.

## Karar döngüsü

Backend `DECISION_INTERVAL_SEC` (varsayılan 5) saniyede bir her sınıfın durumunu toplar ve `app/engine/decision.py` içindeki `decide` ile eylemleri bulur. Ayarlar her turda veritabanından okunur: panelden değişen eşik yeniden başlatmadan bir sonraki turda kullanılır. Komutlar MQTT `set` konusuna gönderilir. Cihaz yanıt vermezse aynı komut en erken 30 saniye sonra yeniden gönderilir; cihaz arada yeni durum bildirdiyse (örn. ışık elle açıldı) beklemeden gönderilir.

Kurallar:

1. Sayı bilinmiyorsa (kare gelmiyor) hiçbir şey kapatılmaz, görev verilmez.
2. Boş sınıfta ışık `light_off_after_min`, klima `ac_off_after_min` dakika sonra kapanır. Süre, sınıfın boşaldığı ya da cihazın açıldığı andan (hangisi sonraysa) sayılır; boş sınıfta elle açılan ışık hemen geri kapanmaz.
3. Klima açıksa kademesi ve hedef sıcaklığı doluluk yüzdesine (`kişi / kapasite`) göre `ac_tiers` listesinden ayarlanır (`app/engine/tiers.py`). Boşken kapanmayı beklerken en alt kademeye iner.
4. Işık ve klima kendiliğinden açılmaz. Işığı sınıfa giren kişi açar; klimayı ön soğutma (K2-12) açacak.
5. **Ön soğutma / ısıtma** (`app/engine/precool.py`): iptal edilmemiş bir dersten önce klima, beklenen kalabalığa göre kademede açılır. Süre = `precool_base_min` + dış sıcaklık `precool_hot_above_c` üstünde ya da `precool_cold_below_c` altında kaldıkça her başlanan `precool_temp_step_c` derece için `precool_temp_step_min` + beklenen doluluk oranı × `precool_occupancy_max_min`; `precool_max_min` ile kesilir. Sınavda sonuç `precool_exam_multiplier` ile çarpılır ve klima bir kademe güçlü çalışır. Bu pencerede klimaya kapatma ve doluluk kuralları dokunmaz, sayı bilinmese de çalışır. Ders başladıktan sonra sınıf boşsa klima en az `ac_off_after_min` dakika açık kalır.
6. IoT'si olmayan sınıf `task_after_min` dakika boşsa görevliye görev açılır. Açık görev varken ya da aynı boş kalma döneminde görev zaten verildiyse yenisi açılmaz. Telegram botu (K1-07) açık görevleri `app/services/tasks.py` ile okur ve kapatır.

Ayarlar (`settings` tablosu; tanımlar, varsayılanlar ve doğrulama `app/settings_catalog.py` içinde):

| Anahtar | Varsayılan | Anlamı |
|---|---|---|
| `light_off_after_min` | 10 | Işık için bekleme süresi, dakika (demoda örn. `0.1` = 6 sn) |
| `ac_off_after_min` | 15 | Klima için bekleme süresi, dakika |
| `task_after_min` | 15 | IoT'siz sınıf için görev verilmeden önceki bekleme, dakika |
| `occupancy_stale_sec` | 30 | Bu süredir sayı gelmiyorsa kişi sayısı "bilinmiyor" |
| `ac_tiers` | %0 → 1 / 25 °C, %34 → 2 / 24 °C, %67 → 3 / 23 °C | `[{"min_pct", "tier", "target_c"}]`; ilk eleman %0'dan başlar, yüzdeler artan sırada, sıcaklık 10–35 °C |

| `precool_*` | 10 dk, > 24 °C, < 12 °C, 2 °C / 5 dk, 10 dk, en çok 45 dk, sınav ×1,5 | Ön soğutma parametreleri (yukarıdaki 5. kural) |
| `venue_type` | `school` | Kullanım yeri: `school` (sınıf, ders) ya da `office` (oda, toplantı); metinleri (`app/services/wording.py`), oda ve ders adlarını (`app/services/venue_names.py`) değiştirir |
| `report_weekday`, `report_hour` | 1, 9 | Haftalık raporun günü (1 pazartesi, 0 kapalı) ve saati (İstanbul) |
| `weather_override_c` | `null` | Demo için elle dış sıcaklık; boşsa Open-Meteo tahmini |
| `energy_price_tl_per_kwh` | 3,0 | Elektrik birim fiyatı, TL/kWh (yer tutucu) |
| `energy_co2_kg_per_kwh` | 0,44 | Şebeke emisyon faktörü, kg CO₂/kWh (yer tutucu) |
| `energy_baseline_off_hour` | 18 | Sistem olmasaydı cihazın en geç kapanacağı saat (İstanbul) |

Yeni bir eşik eklemek için `SETTINGS_CATALOG` içine bir satır eklemek yeter; uygulama açılırken eksik ayarları veritabanına ekler.

Modele sonradan eklenen boş bırakılabilir sütunlar (örn. `devices.on_since`) açılışta var olan veritabanına kendiliğinden eklenir; `data/ecospace.db` dosyasını silmek gerekmez.

## Telegram botu

`.env` içinde `TELEGRAM_BOT_TOKEN` doluysa bot backend ile birlikte başlar (`app/services/telegram_bot.py`).

1. BotFather'dan alınan token'ı `.env`'ye yazıp backend'i başlatın.
2. Görevli, bota `/start` yazsın; bot sohbet numarasını söyler.
3. Numarayı `TELEGRAM_CHAT_ID` satırına yazıp backend'i yeniden başlatın. Yönetici için aynısını `TELEGRAM_ADMIN_CHAT_ID` ile yapın.

Açık görevler bu sohbete "Yapıldı" butonuyla gider; butona yalnızca bu sohbetten basılabilir. Grup da olur (numara eksiyle başlar). Aynı token'ı aynı anda tek bir backend kullanabilir; diğer bilgisayarlarda boş bırakın.

Yöneticiye giden uyarılar: sayım yapan bir kamera `alert_camera_min` dakika susarsa (geri gelince de haber verilir) ve bir görev `alert_task_min` dakika yapılmazsa. Yalnızca backend çalışırken en az bir sayım göndermiş kameralar izlenir.

Haftalık rapor (`app/services/report.py`) yöneticinin sohbetine gider: önlenen kWh, TL, CO₂, en çok boş kalan sınıflar ve görevliye giden görevler. Günü ve saati paneldeki "Haftalık rapor" sayfasından seçilir; yönetici `/rapor` yazınca da gelir. O saatte backend kapalıysa 24 saat içinde açılınca gönderilir.

Boş sınıf sorgusu herkese açıktır: `/bos`, `/bos 120` (en az 120 dakika) ya da "boş sınıf var mı". Kural paneldeki boş sınıf bulucuyla aynıdır (`app/services/empty_rooms.py` ve `frontend/src/pages/EmptyRooms.tsx`); biri değişirse diğeri de değişmeli.

## Hava durumu

`app/services/weather.py` Open-Meteo'dan saatlik sıcaklık tahmini alır (API anahtarı gerekmez; yalnızca konum gider). Konum `.env` içindeki `WEATHER_LATITUDE` ve `WEATHER_LONGITUDE` (varsayılan İstanbul). Tahmin `WEATHER_CACHE_MIN` (30) dakika bellekte tutulur. Servise ulaşılamazsa son tahmin kullanılır, hiç yoksa sıcaklık "bilinmiyor" sayılır ve ön soğutma sıcaklık eki olmadan hesaplanır; yeniden deneme en erken 2 dakika sonra. Demoda mevsimden bağımsız senaryo için `weather_override_c` ayarı tahminin yerine geçer.

## Enerji hesabı

Karar motoru boş sınıfta bir cihazı kapatınca `auto_offs` tablosuna kayıt açılır; cihaz kapandığını bildirince süre başlar, yeniden açılınca biter. Varsayım: sistem olmasaydı cihaz biri yeniden açana kadar ya da en geç `energy_baseline_off_hour` saatinde (İstanbul) kapanırdı. kWh = önlenen süre × cihaz gücü (`devices.power_w`); TL ve CO₂ ayarlardaki birim fiyat ve emisyon faktörüyle. Elle kapatmalar ve IoT'siz sınıflardaki görevler sayılmaz. `GET /api/energy` varsayımları panelde gösterilecek bir metinle birlikte döndürür.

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
