# frontend

React + Vite + TypeScript. Port `5173`.

## Kurulum ve çalıştırma

`frontend/` klasöründen:

```bash
npm install
npm run dev
```

Panel `http://localhost:5173`, kamera sayfası `http://localhost:5173/kamera?sinif=B204`.

Tarayıcı yalnızca bu adrese istek atar; Vite `/api` isteklerini backend'e (`:8000`), `/frame` isteklerini vision'a (`:8001`) iletir. Bu yüzden telefon için tek tünel yeter:

```bash
cloudflared tunnel --url http://localhost:5173
```

Telefonda kamera yalnızca HTTPS adresinde açılır (bilgisayarda `localhost` da olur).

## Yönetim paneli

`/yonetim` giriş ister. Şifre, backend'in okuduğu repo kökündeki `.env` dosyasında `ADMIN_PASSWORD` olarak durur; boşsa giriş kapalıdır. Giriş anahtarı tarayıcı sekmesinde (`sessionStorage`) tutulur: sekme kapanınca ya da süresi dolunca yeniden giriş istenir.

- **Kurallar:** bekleme süreleri ve doluluk kademeleri (`/api/settings`). Kaydedilen değer yeniden başlatmadan karara yansır.
- **Sınıflar ve cihazlar:** sınıf ekleme, düzenleme, silme ve cihaz güçleri (`/api/rooms`, `/api/devices`).
- **Ders programı:** ders ve sınav ekleme, iptal, silme (`/api/schedule`). Saatler İstanbul saatiyle girilir ve gösterilir; sunucuya UTC gider (Türkiye'de yaz saati yok, fark hep +03:00).

## API tipleri

Tipler backend'in şemasından üretilir, elle yazılmaz. Backend çalışırken:

```bash
npm run api:types
```

## Kontrol

```bash
npm run build
npm run lint
```
