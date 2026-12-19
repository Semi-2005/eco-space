"""Medyan / yumuşatma: tek tük hatalı karelerin sayıyı oynatmasını önler.

Her sınıf için son birkaç karenin ortancası alınır. Ortalamanın aksine ortanca,
arada kaçan bir kareden (ör. 12, 12, 0, 12, 12) etkilenmez ve hep tam sayıdır.
"""

from collections import deque
from statistics import median_high


class CountSmoother:
    def __init__(self, window: int = 5, max_age_sec: float = 15.0) -> None:
        self._window = window
        self._max_age = max_age_sec
        self._rooms: dict[str, deque[tuple[float, int]]] = {}

    def update(self, room_id: str, raw: int, now: float) -> int:
        """Yeni sayıyı ekler, yumuşatılmış sayıyı döndürür. `now`: saniye, hep artan saat."""
        # Kamera durup yeniden başlarsa eski sayılar yeniye karışmasın.
        oldest = now - self._max_age
        self._rooms = {room: counts for room, counts in self._rooms.items() if counts[-1][0] >= oldest}

        counts = self._rooms.setdefault(room_id, deque(maxlen=self._window))
        while counts and counts[0][0] < oldest:
            counts.popleft()
        counts.append((now, raw))
        # Pencere dolmadan çift sayıda değer olabilir. Yüksek olan seçilir: dolu sınıfı
        # boş sanmak (ışığın kapanması), boş sınıfı bir an dolu sanmaktan kötüdür.
        return median_high(count for _, count in counts)
