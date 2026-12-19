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
