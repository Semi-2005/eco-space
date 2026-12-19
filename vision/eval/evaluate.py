"""Elle sayım ile model sayımını karşılaştırır. vision/ klasöründen çalıştırılır:

    python -m eval.evaluate
    python -m eval.evaluate --conf 0.35 --imgsz 960

Fotoğraflar, içindeki gerçek kişi sayısını adında taşıyan klasörlerde durur:
data/eval/0/*.jpg, data/eval/1/*.jpg, ... Her kare tek başına sayılır; canlı
kullanımdaki yumuşatma burada yoktur.
"""

import argparse
from collections import Counter
from pathlib import Path

from app.detector import DEFAULT_CONF, DEFAULT_IMGSZ, DEFAULT_WEIGHTS, PersonCounter, decode_image

DEFAULT_FOLDER = Path(__file__).resolve().parents[2] / "data" / "eval"
EXTENSIONS = {".jpg", ".jpeg", ".png"}


def load(folder: Path) -> list[tuple[Path, int]]:
    """(dosya, gerçek kişi sayısı) listesi."""
    return [
        (path, int(directory.name))
        for directory in sorted(folder.iterdir())
        if directory.is_dir() and directory.name.isdigit()
        for path in sorted(directory.iterdir())
        if path.suffix.lower() in EXTENSIONS
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Elle sayım ile model sayımını karşılaştırır")
    parser.add_argument("folder", nargs="?", type=Path, default=DEFAULT_FOLDER)
    parser.add_argument("--weights", type=Path, default=DEFAULT_WEIGHTS)
    parser.add_argument("--conf", type=float, default=DEFAULT_CONF)
    parser.add_argument("--imgsz", type=int, default=DEFAULT_IMGSZ)
    args = parser.parse_args()

    samples = load(args.folder)
    if not samples:
        parser.error(f"{args.folder} içinde sayı adlı klasörlerde fotoğraf yok")
    counter = PersonCounter(args.weights, conf=args.conf, imgsz=args.imgsz)
    results = [(path, true, counter.count(decode_image(path.read_bytes()))) for path, true in samples]

    total = len(results)
    errors = [model - true for _, true, model in results]
    exact = sum(error == 0 for error in errors)
    missed_room = sum(true > 0 and model == 0 for _, true, model in results)
    ghost = sum(true == 0 and model > 0 for _, true, model in results)

    print(f"{args.weights.stem} | conf {args.conf} | imgsz {args.imgsz} | {total} kare")
    print(f"Tam doğru           : {exact}/{total} (%{100 * exact / total:.0f})")
    print(f"En fazla 1 kişi hata: {sum(abs(e) <= 1 for e in errors)}/{total}")
    print(f"Ortalama mutlak hata: {sum(map(abs, errors)) / total:.2f} kişi")
    print(f"Eksik / fazla sayım : {sum(e < 0 for e in errors)} / {sum(e > 0 for e in errors)} kare")
    print(f"Dolu kareyi boş sandı: {missed_room} | boş kareyi dolu sandı: {ghost}")

    print("\nGerçek  Kare  Doğru  Modelin saydıkları")
    for true in sorted({true for _, true, _ in results}):
        counts = Counter(model for _, t, model in results if t == true)
        spread = ", ".join(f"{model} kişi x{n}" for model, n in sorted(counts.items()))
        print(f"{true:>6}  {sum(counts.values()):>4}  {counts[true]:>5}  {spread}")

    wrong = [(path, true, model) for path, true, model in results if model != true]
    if wrong:
        print("\nYanılan kareler (gerçek -> model):")
        for path, true, model in wrong:
            print(f"  {path.parent.name}/{path.name}: {true} -> {model}")


if __name__ == "__main__":
    main()
