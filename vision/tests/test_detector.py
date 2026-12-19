"""Çift kutu eleme testleri; model ve GPU gerekmez. Kutular: x1, y1, x2, y2."""

from app.detector import count_distinct

TORSO = [572, 551, 674, 651]
FULL_BODY = [565, 551, 675, 803]  # aynı kişi, ölçüm fotoğrafındaki gerçek kutular
NEIGHBOUR = [480, 553, 574, 790]


def test_ust_govde_ve_tum_vucut_tek_kisidir():
    assert count_distinct([TORSO, FULL_BODY]) == 1
    assert count_distinct([FULL_BODY, TORSO]) == 1


def test_yan_yana_oturanlar_ayri_sayilir():
    assert count_distinct([NEIGHBOUR, TORSO, FULL_BODY]) == 2


def test_arkada_duran_ayri_sayilir():
    front = [100, 300, 300, 800]
    behind = [110, 180, 290, 500]  # aynı hizada ama başı daha yukarıda
    assert count_distinct([front, behind]) == 2


def test_bos_kare():
    assert count_distinct([]) == 0
