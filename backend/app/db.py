"""Veritabanı bağlantısı ve oturum yönetimi (SQLite + SQLAlchemy)."""

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import DateTime, create_engine, event, inspect, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.types import TypeDecorator

from app.config import get_settings


def utcnow() -> datetime:
    return datetime.now(UTC)


class UTCDateTime(TypeDecorator):
    """Zamanı UTC olarak saklar ve UTC (tz bilgili) olarak geri verir.

    SQLite saat dilimi tutmadığı için değer UTC'ye çevrilip tz bilgisi
    olmadan yazılır; okurken yeniden UTC olarak işaretlenir. Saat dilimi
    olmayan bir değer yazılmak istenirse hata verir, böylece yerel saat
    yanlışlıkla UTC sanılmaz.
    """

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Saat dilimi olmayan zaman kaydedilemez; UTC kullanın.")
        return value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=UTC)


class Base(DeclarativeBase):
    pass


def _make_engine(url: str) -> Engine:
    connect_args = {}
    if url.startswith("sqlite"):
        # FastAPI istekleri farklı iş parçacıklarında çalışır.
        connect_args["check_same_thread"] = False
        database = make_url(url).database
        if database and database != ":memory:":
            Path(database).parent.mkdir(parents=True, exist_ok=True)
    return create_engine(url, connect_args=connect_args)


engine = _make_engine(get_settings().resolved_database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@event.listens_for(Engine, "connect")
def _sqlite_pragmas(dbapi_connection, connection_record) -> None:
    module = type(dbapi_connection).__module__
    if module.startswith("sqlite3"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def init_db() -> None:
    """Tabloları oluşturur (yoksa) ve sonradan eklenen sütunları var olan tablolara ekler."""
    from app import models  # noqa: F401  modellerin Base'e kaydolması için

    Base.metadata.create_all(engine)
    _add_missing_columns()


def _add_missing_columns() -> None:
    """`create_all` var olan tabloya sütun eklemez. Hackathon boyunca göç aracı
    kullanmadığımız için, modele sonradan eklenen boş bırakılabilir sütunlar
    burada eklenir; böylece eski `data/ecospace.db` silinmeden çalışır."""
    inspector = inspect(engine)
    with engine.begin() as connection:
        for table in Base.metadata.sorted_tables:
            if not inspector.has_table(table.name):
                continue
            existing = {column["name"] for column in inspector.get_columns(table.name)}
            for column in table.columns:
                if column.name in existing:
                    continue
                if not column.nullable:
                    raise RuntimeError(
                        f"{table.name}.{column.name} boş bırakılamaz, otomatik eklenemez; veritabanını yeniden oluşturun"
                    )
                column_type = column.type.compile(dialect=engine.dialect)
                connection.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{column.name}" {column_type}'))


def check_db() -> bool:
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return True


def get_db() -> Iterator[Session]:
    """FastAPI bağımlılığı: istek başına bir oturum."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
