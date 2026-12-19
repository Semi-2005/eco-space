# Arayüz sözleşmeleri

**Durum: ONAYLANDI (2026-12-19).** Sözleşme kilitli; bu dosyayı değiştiren PR için üç kişinin de onayı gerekir.

- [x] Kişi 1 (vision)
- [x] Kişi 2 (backend, simulator)
- [x] Kişi 3 (frontend)

**(öneri)** ile işaretli maddeler geliştirme planında yoktu, bu taslakta eklendi. Onaylarken özellikle bunlara bakın.

## Ortak kurallar

- `room_id` sınıf kodudur, örn. `"B204"`. Her yerde aynı yazılır: API, MQTT konusu, veritabanı.
- Zamanlar UTC ve ISO 8601, sonunda `Z`: `"2026-12-19T09:30:00Z"`. Europe/Istanbul'a yalnızca arayüz çevirir.
- Portlar: vision `8001`, MQTT `1883`, backend `8000` (öneri), frontend `5173` (öneri, Vite varsayılanı).

## 1. Kamera karesi: kamera sayfası (Kişi 3) → vision (Kişi 1)

`POST :8001/frame`, `multipart/form-data`

| Alan | Tür | Açıklama |
|---|---|---|
| `room_id` | metin | Sınıf kodu |
| `image` | dosya | JPEG |

Yanıt `200`:

```json
{"count": 12, "raw": 13}
```

- `count`: yumuşatılmış sayı. Yumuşatma gelene kadar (8–20. saat bloğu) `raw` ile aynıdır.
- `raw`: yalnızca bu karedeki sayı.

Hatalar (öneri): görüntü çözülemezse `400`, alan eksikse `422`. Backend'e ulaşılamaması yanıtı bozmaz; kamera sayfası yine `200` alır.

Gönderim aralığı (öneri): 2 saniyede bir kare, uzun kenar en fazla 1280 piksel.

**Gizlilik:** Kare yalnızca bellekte işlenir. Diske yazılmaz, loglanmaz, başka servise iletilmez.

## 2. Kişi sayısı: vision (Kişi 1) → backend (Kişi 2)

`POST /api/occupancy`, `application/json`

```json
{"room_id": "B204", "count": 12, "ts": "2026-12-19T09:30:00Z"}
```

- `count`: yumuşatılmış sayı, `0` veya daha büyük tam sayı.
- `ts`: karenin vision'a ulaştığı an.
- Yalnızca sayı ve zaman gönderilir, görüntü gönderilmez.

Yanıt (öneri): başarılıysa `204`, sınıf kayıtlı değilse `404`.

**Kare gelmezse (öneri):** vision hiçbir şey göndermez, uydurma `0` da göndermez. Backend son `ts` değerinin yaşına bakar; ayarlardaki süreyi aştıysa sayıyı "bilinmiyor" (`null`) sayar ve buna dayanarak kapatma kararı vermez.

## 3. Cihaz komutu ve durumu: backend ↔ simülatör (Kişi 2)

| Yön | Konu | Retained |
|---|---|---|
| Komut (backend → cihaz) | `smartclass/<sınıf>/<light\|ac>/set` | hayır (öneri) |
| Durum (cihaz → backend) | `smartclass/<sınıf>/<light\|ac>/state` | evet |

Örnek: `smartclass/B204/ac/set`. Komut ve durum aynı JSON yükünü kullanır.

Klima:

```json
{"on": true, "tier": 2, "target_c": 24}
```

Işık (öneri):

```json
{"on": true}
```

- Cihaz, komutu uyguladıktan sonra yeni durumunu `state` konusuna yayınlar. Panelde gösterilen her zaman `state` değeridir, gönderilen komut değil.
- Panel MQTT'ye bağlanmaz; cihaz durumunu backend API'sinden okur.

## 4. Panel API'si: backend (Kişi 2) → frontend (Kişi 3)

Tek kaynak FastAPI'nin ürettiği OpenAPI şemasıdır (`/openapi.json`). Frontend tipleri bu şemadan üretilir, elle yazılmaz:

```powershell
npx openapi-typescript http://localhost:8000/openapi.json -o src/api/schema.d.ts
```

İlk uçlar: `POST /api/occupancy` ve `GET /api/rooms`. Kişi 3 backend hazır olana kadar sahte veriyle çalışır.

`GET /api/rooms` yanıtı (öneri; backend hazır olunca OpenAPI şeması geçerlidir):

```json
[
  {
    "id": "B204",
    "name": "B204",
    "capacity": 40,
    "has_iot": true,
    "count": 12,
    "count_ts": "2026-12-19T09:30:00Z",
    "light": {"on": true},
    "ac": {"on": true, "tier": 2, "target_c": 24},
    "ac_mode": "ısıtma"
  }
]
```

`count` bilinmiyorsa `null`. `has_iot` `false` ise `light` ve `ac` `null`. `ac_mode`, açık klimanın yönüdür (`"ısıtma"` ya da `"soğutma"`); cihaz bildirmez, backend dış sıcaklıkla hedeften bulur. Klima kapalıysa ya da sıcaklık bilinmiyorsa `null`.

## 5. Karar motoru (Kişi 2)

```python
decide(state, settings, now) -> list[Action]
```

Saf fonksiyondur: veritabanına, MQTT'ye ve sistem saatine dokunmaz. Eşikler `settings` ile, zaman `now` (UTC) ile gelir. `state` ve `Action` alanlarını Kişi 2 tanımlar.

## Demo sınıfları (öneri)

Dört sınıf, biri IoT'siz. Kodlar ve kapasiteler yer tutucudur, birlikte seçilecek.

| `room_id` | Kapasite | IoT | Demodaki rolü |
|---|---|---|---|
| `B204` | 40 | var | Telefon kamerasıyla canlı sınıf |
| `B205` | 30 | var | Dersi olan dolu sınıf |
| `A101` | 80 | var | Yarınki sınav, ön soğutma |
| `C302` | 30 | **yok** | Görevliye Telegram görevi |
