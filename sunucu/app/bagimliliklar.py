"""JWT kimlik, yonetici rolu ve servis bagimliliklari."""
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.guvenlik import token_dogrula
from app.orm_modeller import KullaniciDB
from app.veritabani import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def mevcut_kullanici(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> KullaniciDB:
    hata = HTTPException(status_code=401, detail="Giris gerekli", headers={"WWW-Authenticate": "Bearer"})
    try:
        claims = token_dogrula(token)
        user_id = int(claims["sub"])
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise hata from None
    user = db.get(KullaniciDB, user_id)
    if user is None:
        raise hata
    return user


def yonetici_gerekli(user: KullaniciDB = Depends(mevcut_kullanici)) -> KullaniciDB:
    if user.rol != "yonetici":
        raise HTTPException(status_code=403, detail="Yonetici yetkisi gerekir")
    return user


def butce_servisi(user: KullaniciDB = Depends(mevcut_kullanici), db: Session = Depends(get_db)):
    from app.servis import ButceServisi
    return ButceServisi(db, kullanici_id=user.id)
