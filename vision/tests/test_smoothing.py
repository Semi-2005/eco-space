"""Medyan yumuşatma testleri."""

from app.smoothing import CountSmoother


def run(counts: list[int], smoother: CountSmoother | None = None, room: str = "B204", start: float = 0.0) -> list[int]:
    """Sayıları 2 saniye arayla (kamera sayfasının aralığı) verir."""
    smoother = smoother or CountSmoother()
    return [smoother.update(room, count, start + 2 * i) for i, count in enumerate(counts)]


def test_tek_hatali_kare_sayiyi_bozmaz():
    assert run([12, 12, 12, 0, 12, 12]) == [12] * 6
    assert run([0, 0, 0, 4, 0, 0]) == [0] * 6


def test_gercek_degisim_uc_karede_yansir():
    assert run([3] * 5 + [0] * 4)[5:] == [3, 3, 0, 0]
    assert run([0] * 5 + [3] * 4)[5:] == [0, 0, 3, 3]


def test_pencere_dolmadan_kararsizlikta_dolu_sayilir():
    assert run([1, 0]) == [1, 1]
    assert run([0, 1]) == [0, 1]


def test_siniflar_birbirine_karismaz():
    smoother = CountSmoother()
    run([5] * 5, smoother, "B204")
    assert run([0], smoother, "B205", start=9) == [0]
    assert run([5], smoother, "B204", start=10) == [5]


def test_kamera_durup_baslayinca_eski_sayilar_unutulur():
    smoother = CountSmoother(max_age_sec=15)
    run([8] * 5, smoother)  # son kare 8. saniyede
    assert run([0], smoother, start=60) == [0]


def test_eski_siniflar_bellekte_birikmez():
    smoother = CountSmoother(max_age_sec=15)
    for i in range(100):
        smoother.update(f"oda-{i}", 1, now=i * 10)
    assert len(smoother._rooms) <= 2
