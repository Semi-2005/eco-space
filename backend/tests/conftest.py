"""Testler gerçek veritabanına dokunmaz: her test oturumu geçici bir SQLite dosyası kullanır."""

import os
import tempfile
from pathlib import Path

# app modülleri içe aktarılmadan ÖNCE ayarlanmalı (motor içe aktarmada kurulur).
_TMP_DIR = tempfile.mkdtemp(prefix="smartclass-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_TMP_DIR, 'test.db').as_posix()}"
# MQTT köprüsü ve karar döngüsü testlerde çalışmaz; gerçek broker'a dokunulmaz.
os.environ["BACKGROUND_SERVICES"] = "false"
# Yönetici girişi testlerde bu şifreyle açılır (ortam değişkeni .env değerini ezer).
os.environ["ADMIN_PASSWORD"] = "test-sifre"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, SessionLocal, engine, init_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def db():
    init_db()
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(engine)


@pytest.fixture
def admin(client):
    """Yönetici olarak giriş yapmış istemci."""
    token = client.post("/api/auth/login", json={"password": "test-sifre"}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client
