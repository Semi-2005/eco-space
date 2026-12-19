# EcoSpace — ortak proje notları

## İlerleme takibi (`progress.md`) — her oturumda uygula

Proje üç kişiyle, her biri kendi Claude oturumunda geliştiriliyor. Görev dağılımı ve ilerleme `progress.md` dosyasında tutulur ve tüm oturumlar onu ortak kaynak olarak kullanır.

1. **Oturum başında** `progress.md` dosyasını oku: aktif blok, kapılar, engeller ve çalıştığın kişinin görevleri. Çalıştığın kişiyi (Kişi 1/2/3) `git config user.name` değerini Ekip tablosuyla eşleştirerek bul. Tabloda yoksa kullanıcıya bir kez sor ve tabloya yaz.
2. **Bir göreve başlarken** satırın sonuna `— sürüyor (Kişi N): <kısa not>` ekle.
3. **Görev bitince** satırı `[x]` yap, `— sürüyor …` notunu sil ve yerine `— bitti YYYY-MM-DD HH:MM` yaz (saat için `date "+%Y-%m-%d %H:%M"`). Bunu yalnızca görev gerçekten çalışıyorsa yap: kodu çalıştırdın ya da ilgili test geçti. Kısmen bittiyse işaretleme; notu `— sürüyor (Kişi N): kalan: …` olarak güncelle.
4. **Kendi bölümüne kayıt düş:** `## Kayıt` altında kendi kişinin başlığına, en üste bir satır ekle: `YYYY-MM-DD HH:MM · görev kimliği · ne oldu`.
5. **Commit:** `progress.md` değişikliğini işi yapan kodla aynı commit'e koy ve commit mesajına görev kimliğini yaz (örn. `K2-06: decision.py bekleme süreleri`).
6. **Yalnızca kendi satırlarına dokun.** Başka kişinin görevini, kullanıcı açıkça söylemedikçe işaretleme. Böylece üç kişinin aynı dosyayı değiştirmesi git çakışması üretmez. Push etmeden önce `git pull --rebase` yap. `progress.md` içinde çakışma çıkarsa iki tarafın işaretlerini de koru.
7. **Plan dışı iş** çıkarsa ilgili bloğa, o kişinin sıradaki boş kimliğiyle yeni satır ekle ve sonuna `(yeni)` yaz.
8. **Başka birini bekliyorsan** `## Engeller` altına kimi, neyi beklediğini yaz. Engel çözülünce satırı sil.
9. **Kapılar:** Bir bloğun tüm görevleri bitince kapı tablosunda durumu `Hazır, denenecek` yap. `Geçti` yalnızca kullanıcı, üç kişinin birlikte denediğini söyleyince yazılır. Aktif blok satırını da o zaman bir sonraki bloğa geçir.
10. Kullanıcı ilerlemeyi sorarsa cevabı `progress.md` dosyasından ver. Dosya, son commit'lerle çelişiyorsa bunu söyle.

## Dizin yapısı

```
/
├─ CLAUDE.md                 # bu dosya (ortak)
├─ progress.md               # görev dağılımı ve ilerleme (tüm Claude oturumları günceller)
├─ README.md                 # jüri için kapsamlı README (Kişi 3, herkes katkı)
├─ .env.example              # gizli değerler için şablon (gerçek .env commit'lenmez)
├─ docker-compose.yml        # opsiyonel: mosquitto
├─ demo-baslat.cmd           # sunum: çift tıklayınca her şeyi açar (demo_baslat.py)
├─ mosquitto/config/         # Kişi 2 — broker yapılandırması (mosquitto.conf)
├─ vision/                   # Kişi 1 — kamera karesi → kişi sayısı
│  ├─ app/main.py            # FastAPI :8001, POST /frame
│  ├─ app/detector.py        # YOLO sarmalayıcı (PersonCounter sınıfı)
│  ├─ app/smoothing.py       # medyan/yumuşatma
│  ├─ app/reporter.py        # sayıyı backend'e iletir
│  ├─ app/privacy.py         # kareleri bellekte tutar, istek boyutunu sınırlar
│  ├─ app/config.py          # .env okuma
│  ├─ tunnel.py              # Cloudflare Tunnel + telefon için QR kod
│  ├─ tests/
│  ├─ training/              # ince ayar scriptleri, Roboflow export
│  └─ eval/                  # elle sayım vs model karşılaştırması
├─ backend/                  # Kişi 2
│  ├─ app/main.py
│  ├─ app/config.py          # .env okuma
│  ├─ app/db.py, models.py, schemas.py
│  ├─ app/settings_catalog.py # karar motoru ayarları: varsayılan, açıklama, doğrulama
│  ├─ app/api/               # rooms.py, occupancy.py, schedule.py, settings.py, tasks.py, devices.py, precool.py, energy.py, auth.py, public.py
│  ├─ app/engine/            # decision.py, precool.py, tiers.py
│  ├─ app/services/          # weather.py, mqtt_client.py, telegram_bot.py, energy.py, state.py (sınıf durumu), empty_rooms.py (boş sınıflar), control.py (karar döngüsü), tasks.py (görevli görevleri), wording.py (okul/ofis metinleri), venue_names.py (okul/ofis oda ve ders adları)
│  ├─ app/seed.py            # demo sınıfları, varsayılan ayarlar
│  ├─ app/demo.py            # demo gününü tek komutla sıfırlar; --canli örnek sayım gönderir
│  └─ tests/
├─ simulator/                # Kişi 2 — sanal ışık/klima cihazları (MQTT)
│  ├─ sim.py
│  └─ tests/
├─ frontend/                 # Kişi 3
│  ├─ src/pages/             # Dashboard, RoomDetail, Admin/*, EmptyRooms, Camera, Devices
│  ├─ src/api/               # client.ts, schema.d.ts (OpenAPI'den üretilir, elle değiştirilmez)
│  ├─ src/hooks/             # usePolling.ts, useRooms.ts, useCameraCounter.ts
│  └─ vite.config.ts         # /api → :8000, /frame → :8001 yönlendirmesi
├─ site/                     # Kişi 3 — tanıtım sitesi
├─ docs/                     # sözleşmeler, README görselleri (images/), sunum notları, global veri kaynakları
└─ data/                     # yerel DB, örnek veri (gitignore: *.db, görüntüler)
```
