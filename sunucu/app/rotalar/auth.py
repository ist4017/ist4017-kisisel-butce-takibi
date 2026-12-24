"""Kayıt, giriş ve hesap silme rotaları."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.bagimliliklar import mevcut_kullanici
from app.guvenlik import sifre_dogrula, sifre_ozetle, token_uret
from app.hiz_siniri import hiz_sinirlayici
from app.modeller import Kullanici, KullaniciKayit, Token
from app.orm_modeller import KullaniciDB
from app.veritabani import get_db

router = APIRouter(prefix="/auth", tags=["Kimlik"])


@router.post("/kayit", response_model=Kullanici, status_code=201)
def auth_kayit(veri: KullaniciKayit, db: Session = Depends(get_db)):
    """Yeni kullanıcı ekler; rol istekten alınmaz, her zaman 'kullanici' olur."""
    kullanici = KullaniciDB(
        kullanici_adi=veri.kullanici_adi,
        sifre_ozeti=sifre_ozetle(veri.sifre),
        rol="kullanici",
    )
    db.add(kullanici)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu kullanıcı adı zaten kayıtlı",
        ) from None
    return kullanici


@router.post("/token", response_model=Token, dependencies=[Depends(hiz_sinirlayici)])
def auth_token(
    form_verisi: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> Token:
    """Form-encoded kullanıcı adı ve şifreyi doğrulayıp JWT döner."""
    stmt = select(KullaniciDB).where(KullaniciDB.kullanici_adi == form_verisi.username)
    kullanici = db.execute(stmt).scalar_one_or_none()
    if kullanici is None or not sifre_dogrula(form_verisi.password, kullanici.sifre_ozeti):
        # Kullanıcı adının var olup olmadığı belli olmasın diye tek mesaj döner.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kullanıcı adı ya da şifre hatalı",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=token_uret(kullanici))


@router.delete("/ben", status_code=204)
def hesabimi_sil(
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
    db: Session = Depends(get_db),
) -> None:
    """Kullanıcıyı ve ona bağlı bütün kayıtları (ON DELETE CASCADE) siler."""
    db.delete(kullanici)
    db.commit()
