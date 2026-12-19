"""Cloudflare Tunnel: arayüzü HTTPS ile açar, telefon kamera sayfasına QR kodla girer.

Telefon tarayıcısı kamerayı yalnızca HTTPS'te açar. Tek tünel yeter: Vite, /api ve
/frame isteklerini backend'e ve vision'a kendisi iletir.

    python tunnel.py                     # port 5173, sınıf B204
    python tunnel.py --port 5174 --room B205
"""

import argparse
import re
import shutil
import socket
import subprocess
import sys
import urllib.request
from pathlib import Path

import segno

PAGE_TITLE = "<title>EcoSpace</title>"
URL_PATTERN = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")


def find_cloudflared() -> str:
    # Yeni kurulunca açık terminallerin PATH'i güncellenmez; kurulum klasörlerine de bak.
    candidates = [
        shutil.which("cloudflared"),
        r"C:\Program Files (x86)\cloudflared\cloudflared.exe",
        r"C:\Program Files\cloudflared\cloudflared.exe",
    ]
    for path in candidates:
        if path and Path(path).exists():
            return path
    sys.exit("cloudflared bulunamadı. Kurulum: winget install --id Cloudflare.cloudflared")


def find_frontend(port: int) -> str:
    """Arayüzün adresini bulur. Portta başka bir uygulama varsa onu internete açmadan durur."""
    found = None
    for host in ("127.0.0.1", "::1"):
        try:
            socket.create_connection((host, port), timeout=2).close()
        except OSError:
            continue  # bu adreste dinleyen yok
        url = f"http://[{host}]:{port}" if ":" in host else f"http://{host}:{port}"
        try:
            with urllib.request.urlopen(url, timeout=5) as response:
                page = response.read().decode("utf-8", "replace")
        except OSError:
            page = ""  # dinleyen var ama bizim sayfamızı vermiyor
        if PAGE_TITLE not in page:
            sys.exit(f"{url} adresinde EcoSpace değil, başka bir uygulama çalışıyor. Tünel açılmadı.")
        found = found or url
    if not found:
        sys.exit(f"{port} portunda arayüz çalışmıyor. Önce frontend/ klasöründe: npm run dev")
    return found


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Kamera sayfasını HTTPS ile telefona açar")
    parser.add_argument("--port", type=int, default=5173, help="arayüzün portu")
    parser.add_argument("--room", default="B204", help="telefonun sayacağı sınıf")
    args = parser.parse_args()

    cloudflared = find_cloudflared()
    target = find_frontend(args.port)
    process = subprocess.Popen(
        # http2 (TCP): kampüs ağı varsayılan QUIC'i (UDP) engelliyor.
        [cloudflared, "tunnel", "--no-autoupdate", "--protocol", "http2", "--url", target],
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    url = None
    ready = False
    tail: list[str] = []
    try:
        for line in process.stderr:
            tail = [*tail[-9:], line]
            if not url and (match := URL_PATTERN.search(line)):
                url = match.group()
            if url and not ready and "Registered tunnel connection" in line:
                ready = True
                camera = f"{url}/kamera?sinif={args.room}"
                segno.make(camera).terminal(compact=True)
                print(f"Telefon: {camera}")
                print(f"Panel:   {url}")
                print("Adresi bilen herkes paneli açabilir. Kapatmak için Ctrl+C.", flush=True)
        if not ready:
            sys.exit("Tünel açılamadı:\n" + "".join(tail))
    except KeyboardInterrupt:
        print("Tünel kapatıldı.")
    finally:
        process.terminate()


if __name__ == "__main__":
    main()
