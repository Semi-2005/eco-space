"""Kullanım yerine göre oda ve toplantı adları (K1-22).

Ofise geçince sınıf kodları oda adına, ders adları toplantı adına döner; okula dönünce eskisi
gelir. Yalnızca görünen adlar değişir: sınıf kodu (`Room.id`) QR, MQTT ve API'de aynı kalır.
Listede olmayan ders adına ve elle verilmiş sınıf adına dokunulmaz.
"""

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Room, Schedule, Task
from app.services.wording import Venue

OFFICE_ROOMS = {
    "A101": "Büyük Salon",
    "B204": "Toplantı Salonu",
    "B205": "Sunum Odası",
    "C302": "Eğitim Odası",
}

# Ders → toplantı. İki yönde de kullanıldığı için toplantı adları tekrar etmemeli.
OFFICE_TITLES = {
    "Fizik I": "Genel Değerlendirme",
    "Fizik I Final": "Yönetim Kurulu Toplantısı",
    "Genel Kimya": "Ekip Eğitimi",
    "Veri Yapıları": "Proje Toplantısı",
    "Algoritmalar": "Sprint Planlama",
    "Lineer Cebir": "Müşteri Sunumu",
    "İstatistik": "Bütçe Görüşmesi",
    "İngilizce": "Oryantasyon",
    "Teknik Çizim": "Tasarım Değerlendirme",
}


def default_room_name(room_id: str, venue: Venue) -> str:
    """Ad verilmemiş sınıfın adı: okulda kodu, ofiste oda adı."""
    return OFFICE_ROOMS.get(room_id, f"Oda {room_id}") if venue == "office" else room_id


def apply_venue_names(db: Session, venue: Venue) -> None:
    """Adları `venue` için olana çevirir; zaten öyleyse bir şey değişmez. Commit çağırana aittir."""
    other: Venue = "school" if venue == "office" else "office"
    for room in db.scalars(select(Room)):
        old, new = default_room_name(room.id, other), default_room_name(room.id, venue)
        if room.name != old:
            continue
        room.name = new
        # Görev metni sınıf adıyla başlar; panelde ve Telegram'da görünür.
        for task in db.scalars(select(Task).where(Task.room_id == room.id)):
            if task.message.startswith(f"{old} "):
                task.message = new + task.message.removeprefix(old)
    for school_title, office_title in OFFICE_TITLES.items():
        old, new = (school_title, office_title) if venue == "office" else (office_title, school_title)
        db.execute(update(Schedule).where(Schedule.title == old).values(title=new))
