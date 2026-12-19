"""Basit yönetici girişi (K3-06): tek şifre, `.env` içindeki `ADMIN_PASSWORD`.

Giriş başarılıysa imzalı ve süreli bir anahtar (token) verilir. Panel bunu
`Authorization: Bearer <token>` başlığıyla gönderir. Sunucu oturum tutmaz
(API durumsuz): anahtar `SECRET_KEY` ve şifreden türetilen bir anahtarla
imzalanır, bu yüzden şifre değişince eski anahtarlar da geçersiz olur.

Korunan uçlar: ayarları, ders programını, sınıfları ve cihazları değiştirenler.
Okuma uçları ve panelden ışık açma/kapama açık kalır.
"""

import base64
import hashlib
import hmac
import time

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from app.config import get_settings

router = APIRouter(prefix="/api/auth", tags=["auth"])

_bearer = HTTPBearer(auto_error=False)


class LoginIn(BaseModel):
    password: str = Field(min_length=1, max_length=256)


class LoginOut(BaseModel):
    token: str
    expires_at: int = Field(description="Anahtarın geçerliliğini yitirdiği an, Unix saniyesi")


def _signing_key() -> bytes:
    settings = get_settings()
    return hashlib.sha256(f"{settings.secret_key}\0{settings.admin_password}".encode()).digest()


def _sign(payload: str) -> str:
    digest = hmac.new(_signing_key(), payload.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")


def issue_token(now: float | None = None) -> LoginOut:
    expires_at = int((now or time.time()) + get_settings().admin_session_hours * 3600)
    payload = f"admin.{expires_at}"
    return LoginOut(token=f"{payload}.{_sign(payload)}", expires_at=expires_at)


def token_valid(token: str, now: float | None = None) -> bool:
    if not get_settings().admin_password:
        return False
    try:
        role, expires_at, signature = token.split(".")
        expires = int(expires_at)
    except ValueError:
        return False
    if role != "admin" or not hmac.compare_digest(signature, _sign(f"{role}.{expires_at}")):
        return False
    return (now or time.time()) < expires


def require_admin(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> None:
    """Yönetici girişi gerektiren uçlara eklenen bağımlılık."""
    if credentials is None or not token_valid(credentials.credentials):
        raise HTTPException(401, "Yönetici girişi gerekli", headers={"WWW-Authenticate": "Bearer"})


@router.post("/login", response_model=LoginOut)
def login(body: LoginIn) -> LoginOut:
    password = get_settings().admin_password
    if not password:
        raise HTTPException(503, "Yönetici şifresi ayarlanmamış: .env dosyasına ADMIN_PASSWORD yazın")
    if not hmac.compare_digest(body.password.encode(), password.encode()):
        time.sleep(0.5)  # şifre denemelerini yavaşlatır
        raise HTTPException(401, "Şifre yanlış")
    return issue_token()


@router.get("/check", status_code=204, dependencies=[Depends(require_admin)])
def check() -> None:
    """Paneldeki anahtar hâlâ geçerli mi: `204` geçerli, `401` yeniden giriş gerekli."""
