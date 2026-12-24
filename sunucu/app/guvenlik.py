"""Şifre özetleme (bcrypt) ve JWT üretme/doğrulama yardımcıları."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.ayarlar import get_ayarlar
from app.orm_modeller import KullaniciDB


def sifre_ozetle(sifre: str) -> str:
    """Şifreyi bcrypt ile özetler. Tuz otomatik üretilir ve özetin içinde saklanır."""
    return bcrypt.hashpw(sifre.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def sifre_dogrula(sifre: str, ozet: str) -> bool:
    """Girilen şifreyi özetteki tuzla yeniden özetleyip karşılaştırır."""
    try:
        return bcrypt.checkpw(sifre.encode("utf-8"), ozet.encode("utf-8"))
    except ValueError:
        # bcrypt 5.x, 72 bayttan uzun şifrede ValueError fırlatır; böyle bir şifre kayıtlı olamaz.
        return False


def token_uret(kullanici: KullaniciDB) -> str:
    """Kullanıcının kimliğini (sub) ve rolünü taşıyan, süreli (exp) bir JWT üretir."""
    ayarlar = get_ayarlar()
    simdi = datetime.now(timezone.utc)
    payload = {
        "sub": str(kullanici.id),
        "rol": kullanici.rol,
        "exp": simdi + timedelta(minutes=ayarlar.access_token_expire_minutes),
    }
    return jwt.encode(payload, ayarlar.secret_key, algorithm=ayarlar.algorithm)


def token_dogrula(token: str) -> dict:
    """İmzayı ve süreyi doğrular; geçersizse jwt.InvalidTokenError fırlatır."""
    ayarlar = get_ayarlar()
    return jwt.decode(token, ayarlar.secret_key, algorithms=[ayarlar.algorithm])
