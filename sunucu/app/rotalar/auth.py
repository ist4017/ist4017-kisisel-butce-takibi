"""Kayıt, giriş ve hesap silme rotaları — kimlik doğrulamanın giriş kapısı."""
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.bagimliliklar import mevcut_kullanici
from app.guvenlik import parola_ozeti, parola_dogrula, token_uret
from app.modeller import KayitGirdisi, KullaniciCiktisi, TokenCiktisi
from app.orm_modeller import KullaniciDB
from app.veritabani import get_db

router = APIRouter(prefix="/auth", tags=["Kimlik"])


class GirisHiziSiniri:
    """Tek süreçli geliştirme kurulumu için anahtar bazlı kayan pencere."""

    def __init__(self, limit: int = 5, pencere_saniye: int = 900):
        from collections import OrderedDict, deque
        from threading import Lock
        self.limit = limit
        self.pencere_saniye = pencere_saniye
        self._denemeler = OrderedDict()
        self._deque = deque
        self._anahtar_siniri = 10000
        self._lock = Lock()

    def kontrol_et(self, anahtar: str) -> None:
        import time
        with self._lock:
            denemeler = self._denemeler.get(anahtar)
            if denemeler is None:
                return
            while denemeler and denemeler[0] <= time.monotonic() - self.pencere_saniye:
                denemeler.popleft()
            if not denemeler:
                self._denemeler.pop(anahtar, None)
                return
            if len(denemeler) >= self.limit:
                kalan = max(1, int(self.pencere_saniye - (time.monotonic() - denemeler[0])))
                raise HTTPException(status_code=429, detail="Cok fazla giris denemesi. Daha sonra tekrar deneyin.",
                                    headers={"Retry-After": str(kalan)})

    def basarisiz(self, anahtar: str) -> None:
        import time
        with self._lock:
            if anahtar not in self._denemeler:
                while len(self._denemeler) >= self._anahtar_siniri:
                    self._denemeler.popitem(last=False)
                self._denemeler[anahtar] = self._deque()
            self._denemeler[anahtar].append(time.monotonic())
            self._denemeler.move_to_end(anahtar)

    def basarili(self, anahtar: str) -> None:
        with self._lock:
            self._denemeler.pop(anahtar, None)

    def sifirla(self) -> None:
        with self._lock:
            self._denemeler.clear()


# IP+kullanıcı adı başına 5 deneme; ayrıca IP başına 20 deneme (farklı kullanıcı adlarıyla denemeyi engeller).
giris_hizi_siniri = GirisHiziSiniri()
ip_hizi_siniri = GirisHiziSiniri(limit=20)


@router.post("/kayit", response_model=KullaniciCiktisi, status_code=status.HTTP_201_CREATED)
def kayit(data: KayitGirdisi, db: Session = Depends(get_db)):
    exists = db.scalar(select(KullaniciDB.id).where(KullaniciDB.kullanici_adi == data.kullanici_adi))
    if exists:
        raise HTTPException(status_code=409, detail="Kullanici adi kullaniliyor")
    user = KullaniciDB(kullanici_adi=data.kullanici_adi, sifre_ozeti=parola_ozeti(data.sifre), rol="kullanici")
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/token", response_model=TokenCiktisi)
def token(request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "bilinmeyen"
    ip_anahtari = f"ip:{ip}"
    anahtar = f"{ip}:{form.username.strip().casefold()}"
    ip_hizi_siniri.kontrol_et(ip_anahtari)
    giris_hizi_siniri.kontrol_et(anahtar)
    user = db.scalar(select(KullaniciDB).where(KullaniciDB.kullanici_adi == form.username))
    if user is None or not parola_dogrula(form.password, user.sifre_ozeti):
        giris_hizi_siniri.basarisiz(anahtar)
        ip_hizi_siniri.basarisiz(ip_anahtari)
        raise HTTPException(status_code=401, detail="Kullanici adi veya sifre hatali",
                            headers={"WWW-Authenticate": "Bearer"})
    giris_hizi_siniri.basarili(anahtar)
    return {"access_token": token_uret(str(user.id), user.rol), "token_type": "bearer"}


@router.delete("/ben", status_code=status.HTTP_204_NO_CONTENT)
def hesabimi_sil(kullanici: KullaniciDB = Depends(mevcut_kullanici), db: Session = Depends(get_db)):
    """Oturumdaki kullanıcıyı ve bağlı kişisel kayıtların tamamını (hesap, işlem,
    kategori, bütçe, tekrar planı) siler. Bağlı satırlar ORM cascade ve
    veritabanı ON DELETE CASCADE kurallarıyla temizlenir."""
    db.delete(kullanici)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
