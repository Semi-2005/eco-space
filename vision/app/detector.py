"""YOLO sarmalayıcı (PersonCounter sınıfı).

Gizlilik: kareler yalnızca bellekte işlenir. Bu modül diske görüntü yazmaz,
dışarıya yalnızca kişi sayısını verir.
"""

import os
import threading
from pathlib import Path

VISION_DIR = Path(__file__).resolve().parent.parent

# Ultralytics ayarlarını proje içinde tut. ultralytics import edilmeden önce ayarlanmalı.
os.environ.setdefault("YOLO_CONFIG_DIR", str(VISION_DIR / ".ultralytics"))

import cv2
import numpy as np
import torch
from ultralytics import YOLO, settings

# Ultralytics'in anonim kullanım istatistiği göndermesini kapat.
if settings["sync"]:
    settings.update({"sync": False})

DEFAULT_WEIGHTS = VISION_DIR / "models" / "yolo26n.pt"
PERSON_CLASS = 0  # COCO sınıf numarası


class PersonCounter:
    """Bir karedeki kişileri sayar."""

    def __init__(
        self,
        weights: str | Path = DEFAULT_WEIGHTS,
        device: str | None = None,
        conf: float = 0.25,
        imgsz: int = 640,
    ) -> None:
        self.device = device or ("cuda:0" if torch.cuda.is_available() else "cpu")
        self.conf = conf
        self.imgsz = imgsz
        self.weights = Path(weights)
        self.weights.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()  # YOLO modeli aynı anda tek iş parçacığında çalışmalı
        self._model = YOLO(str(self.weights))  # dosya yoksa ilk seferde indirilir
        # İlk çıkarım yavaştır; ilk gerçek kare beklemesin diye burada yapılır.
        self.count(np.zeros((imgsz, imgsz, 3), dtype=np.uint8))

    def count(self, image: np.ndarray) -> int:
        """BGR görüntüdeki kişi sayısını döndürür."""
        with self._lock:
            result = self._model.predict(
                image,
                classes=[PERSON_CLASS],
                conf=self.conf,
                imgsz=self.imgsz,
                device=self.device,
                save=False,
                verbose=False,
            )[0]
            return len(result.boxes)


def decode_image(data: bytes) -> np.ndarray:
    """JPEG/PNG baytlarını bellekte BGR görüntüye çevirir; çözülemezse ValueError."""
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR) if data else None
    if image is None:
        raise ValueError("Görüntü çözülemedi")
    return image
