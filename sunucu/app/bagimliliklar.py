"""Rota fonksiyonlarına enjekte edilen bağımlılıklar: kimlik, rol ve servis."""

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.guvenlik import token_dogrula
from app.orm_modeller import KullaniciDB
from app.servis import ButceServisi
from app.veritabani import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def mevcut_kullanici(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> KullaniciDB:
    """Token'ı doğrulayıp kullanıcıyı döner; token geçersizse 401 fırlatır."""
    kimlik_dogrulama_hatasi = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Giriş gerekli",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = token_dogrula(token)
        kullanici_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise kimlik_dogrulama_hatasi from None

    kullanici = db.get(KullaniciDB, kullanici_id)
    if kullanici is None:
        raise kimlik_dogrulama_hatasi
    return kullanici


def yonetici_gerekli(kullanici: KullaniciDB = Depends(mevcut_kullanici)) -> KullaniciDB:
    """Giriş yapmış ama yönetici olmayan kullanıcıya 403 döner."""
    if kullanici.rol != "yonetici":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işlem için yönetici yetkisi gerekir",
        )
    return kullanici


def butce_servisi(
    db: Session = Depends(get_db),
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
) -> ButceServisi:
    """Servisi isteği yapan kullanıcının kimliğiyle kurar; her sorgu ona süzülür."""
    return ButceServisi(db, kullanici_id=kullanici.id)
