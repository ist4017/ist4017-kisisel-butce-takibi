"""Tekrarlayan islem sablonlarini saatlik kontrol eden basit worker."""
import logging
import time
from datetime import date

from sqlalchemy import select

from app.orm_modeller import YinelenenIslemDB
from app.servis import ButceServisi
from app.veritabani import SessionLocal

logger = logging.getLogger("butce.worker")


def bir_kez_calistir() -> int:
    ay = date.today().strftime("%Y-%m")
    with SessionLocal() as db:
        user_ids = db.scalars(select(YinelenenIslemDB.kullanici_id).where(
            YinelenenIslemDB.aktif.is_(True)).distinct()).all()
    toplam = 0
    for user_id in user_ids:
        # Her kullanıcı kendi oturumunda işlenir; bir kullanıcının hatası diğerlerini durdurmaz.
        try:
            with SessionLocal() as db:
                toplam += ButceServisi(db, user_id).yinelenenleri_uret(ay)
        except Exception:
            logger.exception("Tekrarlayan işlem üretilemedi (kullanici_id=%s)", user_id)
    return toplam


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    while True:
        try:
            bir_kez_calistir()
        except Exception:
            logger.exception("Worker turu başarısız; bir sonraki turda yeniden denenecek")
        time.sleep(3600)


if __name__ == "__main__":
    main()
