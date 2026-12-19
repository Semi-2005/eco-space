# EcoSpace — ortak proje notları

## Dizin yapısı

```
/
├─ CLAUDE.md                 # bu dosya (ortak)
├─ README.md                 # jüri için kapsamlı README (Kişi 3, herkes katkı)
├─ .env.example              # gizli değerler için şablon (gerçek .env commit'lenmez)
├─ docker-compose.yml        # opsiyonel: mosquitto
├─ vision/                   # Kişi 1 — kamera karesi → kişi sayısı
│  ├─ app/main.py            # FastAPI :8001, POST /frame
│  ├─ app/detector.py        # YOLO sarmalayıcı (PersonCounter sınıfı)
│  ├─ app/smoothing.py       # medyan/yumuşatma
│  ├─ training/              # ince ayar scriptleri, Roboflow export
│  └─ eval/                  # elle sayım vs model karşılaştırması
├─ backend/                  # Kişi 2
│  ├─ app/main.py
│  ├─ app/config.py          # .env okuma
│  ├─ app/db.py, models.py, schemas.py
│  ├─ app/api/               # rooms.py, occupancy.py, schedule.py, settings.py, tasks.py, energy.py, auth.py, public.py
│  ├─ app/engine/            # decision.py, precool.py, tiers.py
│  ├─ app/services/          # weather.py, mqtt_client.py, telegram_bot.py, energy.py
│  ├─ app/seed.py            # demo verisi (sınıflar, program, varsayılan ayarlar)
│  └─ tests/
├─ simulator/                # Kişi 2 — sanal ışık/klima cihazları (MQTT)
│  └─ sim.py
├─ frontend/                 # Kişi 3
│  └─ src/pages/             # Dashboard, RoomDetail, Admin/*, EmptyRooms, Camera, Devices
├─ site/                     # Kişi 3 — tanıtım sitesi
├─ docs/                     # mimari diyagram, sunum notları, global veri kaynakları
└─ data/                     # yerel DB, örnek veri (gitignore: *.db, görüntüler)
```
