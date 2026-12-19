"""Tek bir görüntüde kişi sayar. vision/ klasöründen çalıştırılır:

    python -m eval.count_image                # Ultralytics'in örnek karesi
    python -m eval.count_image foto.jpg
"""

import argparse
import time
from pathlib import Path

from app.detector import PersonCounter, decode_image
from ultralytics.utils import ASSETS


def main() -> None:
    parser = argparse.ArgumentParser(description="Tek görüntüde kişi sayımı")
    parser.add_argument("image", nargs="?", type=Path, default=ASSETS / "bus.jpg")
    parser.add_argument("--device", help="örn. cuda:0 veya cpu (varsayılan: varsa CUDA)")
    args = parser.parse_args()

    image = decode_image(args.image.read_bytes())
    counter = PersonCounter(device=args.device)

    start = time.perf_counter()
    count = counter.count(image)
    elapsed_ms = (time.perf_counter() - start) * 1000

    print(f"{args.image.name}: {count} kişi | {counter.weights.stem} | {counter.device} | {elapsed_ms:.0f} ms")


if __name__ == "__main__":
    main()
