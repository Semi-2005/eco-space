"""Sunum demosunu tek seferde açar: broker, simülatör, sayım, backend, panel, tünel ve sahne verisi.

Windows'ta `demo-baslat.cmd` dosyasına çift tıklamak yeter. Her adım çalıştığı görülünce
sonrakine geçilir, çöken ya da yanıt vermeyen servis yeniden açılır, pencere kapanınca hepsi kapanır.

    .venv\\Scripts\\python demo_baslat.py
    .venv\\Scripts\\python demo_baslat.py --tarayicisiz   # paneli tarayıcıda açmaz

Sahne akışı ve roller: docs/demo-akisi.md
"""

import ctypes
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import webbrowser
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WINDOWS = os.name == "nt"
LOGS = Path(tempfile.gettempdir()) / "ecospace-demo"
PANEL = "http://localhost:5173"
BACKEND = "http://127.0.0.1:8000"
VISION = "http://127.0.0.1:8001"
LOCK_PORT = 47811  # aynı anda ikinci kez açılmasın diye tutulur
MIN_FREE_GB = 5
MENU = "b: başa al   k: QR'ı aç   d: durum   y: telefonsuz yedek   q: kapat   (harfi yazıp Enter)"

# Karar motoru saniyede bir bakar: görev klimadan hep yaklaşık 5 saniye sonra gelir.
CHILD_ENV = {"DECISION_INTERVAL_SEC": "1", **os.environ, "PYTHONUNBUFFERED": "1", "PYTHONUTF8": "1"}

_local = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_print_lock = threading.Lock()


class StartError(Exception):
    """Demo bu hâliyle açılamaz; mesaj kullanıcıya gösterilir."""


def say(text: str = "") -> None:
    with _print_lock:
        print(text, flush=True)


def note(text: str) -> None:
    say(f"{datetime.now():%H:%M:%S}  {text}")


def venv_python(folder: Path) -> Path:
    return folder / ".venv" / ("Scripts/python.exe" if WINDOWS else "bin/python")


def get(url: str, timeout: float = 5) -> str | None:
    """Sayfanın metni; yanıt yoksa None."""
    opener = _local if "localhost" in url or "127.0.0.1" in url else urllib.request.build_opener()
    try:
        with opener.open(url, timeout=timeout) as response:
            return response.read().decode("utf-8", "replace")
    except (OSError, ValueError):
        return None


def wait_for(check, timeout: float, pause: float = 1):
    """`check` doğru bir değer döndürene kadar bekler; süre dolarsa None."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if result := check():
            return result
        time.sleep(pause)
    return None


def port_open(port: int) -> bool:
    for host in ("127.0.0.1", "::1"):
        try:
            socket.create_connection((host, port), timeout=1).close()
            return True
        except OSError:
            continue
    return False


# --- Pencere kapanınca servisler de kapansın ---


def _create_job():
    """Windows iş nesnesi: bu program nasıl kapanırsa kapansın içindeki servisler de kapanır."""
    if not WINDOWS:
        return None

    class Limits(ctypes.Structure):
        # JOBOBJECT_EXTENDED_LIMIT_INFORMATION; yalnızca LimitFlags kullanılıyor.
        _fields_ = [
            ("times", ctypes.c_int64 * 2),
            ("LimitFlags", ctypes.c_uint32),
            ("sizes", ctypes.c_size_t * 2),
            ("ActiveProcessLimit", ctypes.c_uint32),
            ("Affinity", ctypes.c_size_t),
            ("classes", ctypes.c_uint32 * 2),
            ("io", ctypes.c_uint64 * 6),
            ("memory", ctypes.c_size_t * 4),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = ctypes.c_void_p
    job = ctypes.c_void_p(kernel.CreateJobObjectW(None, None))
    limits = Limits(LimitFlags=0x2000)  # KILL_ON_JOB_CLOSE
    if not kernel.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
        return None
    return job


_job = _create_job()


def spawn(command: list[str | Path], cwd: Path, output) -> subprocess.Popen:
    process = subprocess.Popen(
        [str(part) for part in command], cwd=cwd, env=CHILD_ENV, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT
    )
    if _job:
        ctypes.WinDLL("kernel32").AssignProcessToJobObject(_job, ctypes.c_void_p(int(process._handle)))
    return process


def stop(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    if WINDOWS:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True)
    else:
        process.terminate()
    try:
        process.wait(10)
    except subprocess.TimeoutExpired:
        process.kill()


class Service:
    def __init__(self, name: str, command: list[str | Path], cwd: Path, healthy=None, timeout: float = 60) -> None:
        self.name = name
        self.command = command
        self.cwd = cwd
        self.healthy = healthy  # None ise yalnızca sürecin yaşadığına bakılır
        self.timeout = timeout
        self.process: subprocess.Popen | None = None
        self.misses = 0
        self.log = LOGS / f"{name}.log"

    def alive(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def start(self) -> bool:
        stop(self.process)
        self.misses = 0
        with open(self.log, "ab") as output:
            self.process = spawn(self.command, self.cwd, output)
        if self.healthy is None:
            time.sleep(2)
            return self.alive()
        return bool(wait_for(lambda: not self.alive() or self.healthy(), self.timeout)) and self.alive()

    def tail(self) -> str:
        try:
            lines = self.log.read_text("utf-8", "replace").strip().splitlines()[-8:]
        except OSError:
            return ""
        # Bot anahtarı log'a yazılmıyor; yine de ekrana çıkma ihtimali bırakılmaz.
        return re.sub(r"\d{6,}:[A-Za-z0-9_-]{25,}", "<gizli>", "\n".join(f"      {line}" for line in lines))


# --- Hazırlık ---


def check_setup() -> None:
    python, vision_python = venv_python(ROOT), venv_python(ROOT / "vision")
    for path, what in (
        (python, "backend paketleri"),
        (vision_python, "sayım (vision) paketleri"),
        (ROOT / "frontend/node_modules/vite/bin/vite.js", "arayüz paketleri"),
        (ROOT / ".env", ".env dosyası"),
    ):
        if not path.exists():
            raise StartError(f"{what} yok: {path}\n   Kurulum: README.md")
    if not shutil.which("node"):
        raise StartError("Node.js bulunamadı. Kurulum: README.md")

    values = dict(
        line.split("=", 1) for line in (ROOT / ".env").read_text("utf-8").splitlines() if "=" in line and not line.startswith("#")
    )
    for key, effect in {
        "ADMIN_PASSWORD": "yönetim sayfasına girilemez",
        "TELEGRAM_BOT_TOKEN": "Telegram çalışmaz",
        "TELEGRAM_CHAT_ID": "görevliye görev gitmez",
        "TELEGRAM_ADMIN_CHAT_ID": "yöneticiye uyarı ve rapor gitmez",
    }.items():
        if not os.environ.get(key, values.get(key, "")).strip():
            say(f"  ! .env içinde {key} boş: {effect}")

    free = free_memory_gb()
    if free is not None and free < MIN_FREE_GB:
        say(f"  ! Bellekte yalnızca {free:.1f} GB yer var, sayım durabilir. Gereksiz programları kapatın.")


def free_memory_gb() -> float | None:
    """Programların daha ne kadar bellek ayırabileceği (RAM ve disk belleği)."""
    if not WINDOWS:
        return None

    class Memory(ctypes.Structure):
        _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32), ("values", ctypes.c_uint64 * 7)]

    memory = Memory(length=ctypes.sizeof(Memory))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
    return memory.values[3] / 1024**3  # ullAvailPageFile


def keep_awake() -> None:
    if WINDOWS:
        # ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED: program açıkken ekran uyumaz.
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000003)


def close_leftovers() -> None:
    """Önceki denemeden kalan servisleri kapatır; yalnızca bu projenin süreçlerine dokunur."""
    if WINDOWS:
        script = (
            "Get-CimInstance Win32_Process | Where-Object { $_.Name -in 'python.exe','node.exe','cloudflared.exe' } | "
            "ForEach-Object { [string]$_.ProcessId + '|' + $_.CommandLine }"
        )
        listing = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True, encoding="utf-8", errors="replace"
        ).stdout
        ours = re.compile(
            r"simulator[\\/]sim\.py|app\.main:app --port 800[01]\b|app\.demo\b|tunnel\.py"
            r"|eco-space[\\/]frontend[\\/].*vite|cloudflared.*(tunnel).*:5173",
            re.IGNORECASE,
        )
        pids = [line.split("|", 1)[0] for line in listing.splitlines() if "|" in line and ours.search(line.split("|", 1)[1])]
        for pid in pids:
            subprocess.run(["taskkill", "/F", "/T", "/PID", pid], capture_output=True)
        if pids:
            say("  ✓ Önceki denemeden kalan servisler kapatıldı")
            time.sleep(1)
    # Süreç adından tanınmayan ama yanıtından bizim olduğu anlaşılan servis de kapatılır.
    for port, what, url, mark in (
        (8000, "sunucu", f"{BACKEND}/api/health", '"mqtt"'),
        (8001, "sayım", f"{VISION}/health", '"model"'),
        (5173, "panel", PANEL, "<title>EcoSpace</title>"),
    ):
        if not port_open(port):
            continue
        owner = port_owner(port)
        if owner and mark in (get(url) or ""):
            subprocess.run(["taskkill", "/F", "/T", "/PID", owner[0]], capture_output=True)
            if wait_for(lambda: not port_open(port), 10):
                say(f"  ✓ Açık kalmış eski {what} kapatıldı")
                continue
        program = f" ({owner[1]}, PID {owner[0]})" if owner else ""
        raise StartError(f"{port} portunu başka bir program kullanıyor{program}. Burada {what} çalışmalı; o programı kapatıp yeniden deneyin.")


def port_owner(port: int) -> tuple[str, str] | None:
    """Portu dinleyen sürecin (PID, ad) bilgisi; bulunamazsa None."""
    if not WINDOWS:
        return None
    script = (
        f"$p = (Get-NetTCPConnection -State Listen -LocalPort {port} | Select-Object -First 1).OwningProcess; "
        "if ($p) { [string]$p + '|' + (Get-Process -Id $p).ProcessName }"
    )
    found = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True).stdout.strip()
    pid, _, name = found.partition("|")
    return (pid, name) if pid.isdigit() else None


def start_broker() -> None:
    if port_open(1883):
        return
    docker = shutil.which("docker")
    if not docker:
        raise StartError("Docker bulunamadı; cihazların haberleştiği broker açılamıyor.")

    def docker_ready() -> bool:
        try:
            return subprocess.run([docker, "info"], capture_output=True, timeout=20).returncode == 0
        except subprocess.TimeoutExpired:
            return False

    if not docker_ready():
        desktop = next(
            (
                path
                for path in (
                    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/DockerDesktop/Docker Desktop.exe",
                    Path(r"C:\Program Files\Docker\Docker\Docker Desktop.exe"),
                )
                if path.exists()
            ),
            None,
        )
        if desktop is None:
            raise StartError("Docker Desktop kapalı. Açıp yeniden deneyin.")
        say("    Docker Desktop açılıyor, 1–2 dakika sürebilir…")
        os.startfile(desktop)
        if not wait_for(docker_ready, 240, 3):
            raise StartError("Docker Desktop açılmadı. Elle açıp hazır olunca yeniden deneyin.")
    if not wait_for(lambda: port_open(1883), 10):
        subprocess.run([docker, "compose", "up", "-d"], cwd=ROOT, capture_output=True)
    if not wait_for(lambda: port_open(1883), 60):
        raise StartError("MQTT broker açılmadı. `docker compose up -d` çıktısına bakın.")


# --- Tünel ---


class Tunnel:
    """`vision/tunnel.py`: çıktısı okunur, QR ve adres buradan alınır.

    Cloudflare yeni adresi 5–90 saniyede yayınlar. Adres daha önce sorulursa okul ağının DNS'i
    "yok" yanıtını bir dakika hatırlar ve telefon da giremez. Bu yüzden ilk soru geç sorulur,
    QR ise adres gerçekten açılınca gösterilir.
    """

    FIRST_CHECK_SEC = 40
    GIVE_UP_SEC = 240

    def __init__(self) -> None:
        self.opened = False
        self.process: subprocess.Popen | None = None
        self.camera: str | None = None
        self.qr: list[str] = []

    def alive(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def start(self) -> bool:
        stop(self.process)
        self.camera, self.qr, self.opened = None, [], False
        vision = ROOT / "vision"
        self.process = spawn([venv_python(vision), "tunnel.py"], vision, subprocess.PIPE)
        threading.Thread(target=self._read, args=(self.process,), daemon=True).start()
        if not wait_for(lambda: self.camera or not self.alive(), 60) or not self.camera:
            return False
        threading.Thread(target=self._announce, args=(self.process,), daemon=True).start()
        return True

    def _announce(self, process: subprocess.Popen) -> None:
        """Adres açılınca QR'ı gösterir; tünel bu arada yeniden açıldıysa sessizce biter."""
        time.sleep(self.FIRST_CHECK_SEC)
        deadline = time.monotonic() + self.GIVE_UP_SEC
        while process is self.process and process.poll() is None:
            self.opened = self.reachable()
            if self.opened or time.monotonic() > deadline:
                break
            time.sleep(10)
        if process is not self.process or process.poll() is not None:
            return
        self.show()
        if self.opened:
            note("✓ Telefon adresi açıldı: Emir QR'ı şimdi okutabilir (k: büyük göster)")
        else:
            note("! Adres bu bilgisayardan açılmadı. Emir yine de denesin; olmazsa y: telefonsuz yedek")

    def _read(self, process: subprocess.Popen) -> None:
        with open(LOGS / "tunel.log", "ab") as log:
            for raw in process.stdout:
                log.write(raw)
                log.flush()
                line = raw.decode("utf-8", "replace").rstrip()
                if match := re.search(r"Telefon:\s*(\S+)", line):
                    self.camera = match.group(1)
                elif self.camera is None:
                    self.qr.append(line)

    def reachable(self) -> bool:
        return bool(self.camera) and get(self.camera.split("/kamera")[0] + "/api/venue", 10) is not None

    def show(self) -> None:
        say("\n".join(self.qr))
        say(f"\n  Emir'in telefonu: {self.camera}")

    def open_image(self) -> None:
        if not self.camera:
            return say("  Tünel kapalı, QR yok.")
        if not self.opened:
            say("  Adres henüz açılmadı, Emir açıldı yazısını beklesin.")
        image = LOGS / "qr.png"
        code = "import segno, sys; segno.make(sys.argv[1]).save(sys.argv[2], scale=14, border=3)"
        subprocess.run([venv_python(ROOT / "vision"), "-c", code, self.camera, image], check=False)
        webbrowser.open(image.as_uri())


# --- Demo ---


class Demo:
    def __init__(self) -> None:
        python, vision = venv_python(ROOT), ROOT / "vision"
        uvicorn = ["-m", "uvicorn", "app.main:app", "--port"]
        self.simulator = Service("simulator", [python, "simulator/sim.py"], ROOT)
        self.vision = Service(
            "sayim", [venv_python(vision), *uvicorn, "8001"], vision, lambda: get(f"{VISION}/health", 8) is not None, 120
        )
        self.backend = Service(
            "backend", [python, *uvicorn, "8000"], ROOT / "backend", lambda: get(f"{BACKEND}/api/health", 8) is not None
        )
        self.panel = Service(
            "panel",
            [shutil.which("node") or "node", "node_modules/vite/bin/vite.js", "--strictPort"],
            ROOT / "frontend",
            lambda: "EcoSpace" in (get(PANEL, 8) or ""),
        )
        self.services = [self.simulator, self.vision, self.backend, self.panel]
        self.tunnel = Tunnel()
        self.stage: subprocess.Popen | None = None
        self.backup = ""  # "dolu" ya da "bos": telefonsuz yedek
        self.busy = threading.RLock()  # komut çalışırken gözcü araya girmesin
        self.closing = False

    # Açılış

    def start(self, title: str, service: Service, attempts: int = 3) -> None:
        for attempt in range(attempts):
            if service.start():
                say(f"  ✓ {title}")
                return
            if attempt < attempts - 1:
                say(f"    {title} açılmadı, yeniden deneniyor…")
        raise StartError(f"{title} açılamadı. Log: {service.log}\n{service.tail()}")

    def open_all(self) -> None:
        say("\nServisler açılıyor (1–2 dakika)")
        start_broker()
        say("  ✓ Cihaz haberleşmesi (MQTT)")
        self.start("Sanal ışık ve klimalar", self.simulator)
        # Backend açılmadan sıfırlanır: önceki denemeden kalan açık görev Telegram'a gitmesin.
        reset = subprocess.run(
            [venv_python(ROOT), "-m", "app.demo"], cwd=ROOT / "backend", env=CHILD_ENV, capture_output=True, text=True, encoding="utf-8"
        )
        if reset.returncode != 0:
            raise StartError(f"Demo verisi kurulamadı:\n{reset.stderr[-600:]}")
        self.start("Sunucu ve Telegram botu", self.backend)
        self.start("Kişi sayımı", self.vision)
        self.start("Panel", self.panel)
        if self.tunnel.start():
            say("  ✓ Telefon tüneli kuruldu. Adresin açılması 1–3 dakika sürebilir, QR o zaman görünecek.")
        else:
            say("  ! Telefon tüneli açılamadı. İnternete bakın; arka planda denemeye devam edilecek.")

    def run_demo(self, *arguments: str) -> None:
        """Sahne sayımlarını gönderen süreç; aynı anda yalnızca biri çalışır."""
        stop(self.stage)
        with open(LOGS / "sahne.log", "ab") as output:
            self.stage = spawn([venv_python(ROOT), "-m", "app.demo", *arguments], ROOT / "backend", output)

    def reset(self) -> None:
        """Demoyu başa alır ve panel gerçekten başlangıç hâline gelene kadar bekler."""
        say("\nDemo başa alınıyor (yaklaşık 25 saniye)…")
        self.backup = ""
        self.run_demo("--sahne")
        time.sleep(8)  # sıfırlama bitip cihazlar açılsın
        problem = ""
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            problem = self.start_problem()
            if not problem:
                say("  ✓ A101 karanlık, B204 ve B205 aydınlık, panel Okul modunda")
                say("\n  HAZIR.\n" if self.tunnel.opened else "\n  Panel hazır, telefon adresi bekleniyor.\n")
                break
            time.sleep(2)
        else:
            say(f"  ! {problem}\n")
        say(f"  {MENU}")

    def rooms(self) -> dict[str, dict]:
        return {room["id"]: room for room in json.loads(get(f"{BACKEND}/api/rooms") or "[]")}

    def start_problem(self) -> str:
        """Panel sahne başlangıcındaki gibi değilse nedeni; hazırsa boş metin."""
        rooms = self.rooms()
        if not {"A101", "B204", "B205", "C302"} <= rooms.keys():
            return "Sınıflar gelmedi, sunucuya ulaşılamıyor. b ile yeniden deneyin."
        light = {code: (room["light"] or {}).get("on") for code, room in rooms.items()}
        if rooms["B204"]["count"] is not None and not light["B204"]:
            return "B204 karardı: telefon boş yeri sayıyor. Emir sayımı durdursun, sonra b ile başa alın."
        if not light["B204"] or not light["B205"]:
            return "B204 ya da B205'in ışığı açılmadı. b ile yeniden deneyin."
        if light["A101"]:
            return "A101'in ışığı kapanmadı. b ile yeniden deneyin."
        if json.loads(get(f"{BACKEND}/api/venue") or "{}").get("venue") != "school":
            return "Panel Ofis modunda. b ile yeniden deneyin."
        return ""

    def run_backup(self) -> None:
        """Telefon ya da tünel çalışmazsa: B204'ün sayısı elle verilir; ikinci basışta boşalır."""
        if self.backup != "dolu":
            self.backup = "dolu"
            self.run_demo("--canli", "B204=3", "B205=26", "A101=0", "C302=14")
            say("  Telefonsuz yedek: B204'te 3 kişi. Emir sayımı durdursun.")
            say("  \"Herkes çıktı\" derken yeniden y yazın. Jüriye sayının elle verildiğini söyleyin.")
        else:
            self.backup = "bos"
            self.run_demo("--canli", "B204=0", "B205=26", "A101=0", "C302=0")
            say("  B204 ve C302 boşaltıldı: ışık 15, klima 30, görev 35 saniye sonra.")

    # Çalışırken

    def watch(self) -> None:
        """Çöken ya da üç kez üst üste yanıt vermeyen servisi yeniden açar."""
        while not self.closing:
            time.sleep(4)
            for service in self.services:
                if service.alive() and (service.healthy is None or service.healthy()):
                    service.misses = 0
                    continue
                service.misses += 1
                if (service.alive() and service.misses < 3) or self.closing:
                    continue
                with self.busy:
                    if self.closing:
                        return
                    note(f"! {service.name} durdu, yeniden açılıyor…")
                    note(f"✓ {service.name} yeniden çalışıyor" if service.start() else f"! {service.name} açılamadı. Log: {service.log}")
            if not self.tunnel.alive() and not self.closing:
                with self.busy:
                    if self.closing:
                        return
                    if self.tunnel.start():
                        note("! Tünel yeniden kuruldu, adres DEĞİŞTİ. Yeni QR 1–3 dakikada görünecek, beklemeyecekseniz y: yedek")

    def status(self) -> None:
        for service in self.services:
            works = service.alive() and (service.healthy is None or service.healthy())
            say(f"  {'✓' if works else '!'} {service.name}")
        # Adres daha açılmadıysa burada da sorulmaz (bkz. Tunnel).
        works = self.tunnel.alive() and self.tunnel.opened and self.tunnel.reachable()
        say(f"  {'✓' if works else '!'} tünel  {self.tunnel.camera or ''}{'' if self.tunnel.opened else '  (adres bekleniyor)'}")
        for room in self.rooms().values():
            on = {True: "açık", False: "kapalı", None: "yok"}
            light, ac = ((room[kind] or {}).get("on") for kind in ("light", "ac"))
            say(f"    {room['name']}: {'?' if room['count'] is None else room['count']} kişi, ışık {on[light]}, klima {on[ac]}")
        free = free_memory_gb()
        if free is not None:
            say(f"    Boş bellek: {free:.1f} GB{'  (az, gereksiz programları kapatın)' if free < MIN_FREE_GB else ''}")

    def commands(self) -> None:
        actions = {"b": self.reset, "k": self.tunnel.open_image, "d": self.status, "y": self.run_backup}
        for line in sys.stdin:
            key = line.strip().lower()
            if key == "q":
                return
            if action := actions.get(key):
                with self.busy:
                    action()
            else:
                say(f"  {MENU}")

    def close(self) -> None:
        self.closing = True
        stop(self.stage)
        stop(self.tunnel.process)
        for service in self.services:
            stop(service.process)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    lock = socket.socket()
    try:
        lock.bind(("127.0.0.1", LOCK_PORT))
    except OSError:
        say("Demo zaten açık, öbür pencereyi kullanın.")
        return 1

    LOGS.mkdir(exist_ok=True)
    for old in LOGS.glob("*.log"):
        old.unlink(missing_ok=True)
    say("EcoSpace demo\n")
    demo = Demo()
    try:
        check_setup()
        close_leftovers()
        keep_awake()
        demo.open_all()
        if "--tarayicisiz" not in sys.argv:
            webbrowser.open(PANEL)
            webbrowser.open(f"{PANEL}/yonetim")
        demo.reset()
        threading.Thread(target=demo.watch, daemon=True).start()
        demo.commands()
    except StartError as error:
        say(f"\n  ✗ {error}")
        return 1
    except KeyboardInterrupt:
        pass
    finally:
        say("\nKapatılıyor…")
        demo.close()
    say("Hepsi kapandı.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
