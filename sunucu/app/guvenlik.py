"""bcrypt parola ozeti ve imzali JWT yardimcilari."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256

import bcrypt
import jwt

from app.ayarlar import get_ayarlar


def parola_ozeti(parola: str) -> str:
    # bcrypt yalnizca ilk 72 bayti kabul eder; SHA-256 on ozeti UTF-8 uzunlugunu sinirlar.
    return bcrypt.hashpw(sha256(parola.encode("utf-8")).digest(), bcrypt.gensalt()).decode("utf-8")


def parola_dogrula(parola: str, ozet: str) -> bool:
    try:
        return bcrypt.checkpw(sha256(parola.encode("utf-8")).digest(), ozet.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def token_uret(subject: str, rol: str) -> str:
    ayarlar = get_ayarlar()
    now = datetime.now(timezone.utc)
    claims = {"sub": subject, "rol": rol,
              "exp": now + timedelta(minutes=ayarlar.access_token_expire_minutes)}
    return jwt.encode(claims, ayarlar.secret_key, algorithm=ayarlar.algorithm)


def token_dogrula(token: str) -> dict:
    ayarlar = get_ayarlar()
    return jwt.decode(token, ayarlar.secret_key, algorithms=[ayarlar.algorithm])
