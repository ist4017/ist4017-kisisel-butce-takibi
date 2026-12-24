"""Yinelenen işlemleri saatte bir kontrol edip oluşturan arka plan süreci.

Çalıştırma: `python -m app.worker`
"""

import logging
import time
from datetime import date

from sqlalchemy import select

from app.orm_modeller import YinelenenIslemDB
from app.servis import ButceServisi
from app.veritabani import SessionLocal

BEKLEME_SANIYE = 3600

logger = logging.getLogger("butce.worker")


def bir_kez_calistir() -> int:
    ay = date.today().strftime("%Y-%m")
    with SessionLocal() as db:
        stmt = (
            select(YinelenenIslemDB.kullanici_id)
            .where(YinelenenIslemDB.aktif.is_(True))
            .distinct()
        )
        kullanici_idleri = db.execute(stmt).scalars().all()

    toplam = 0
    for kullanici_id in kullanici_idleri:
        # Her kullanıcı kendi oturumunda işlenir; birinin hatası diğerlerini durdurmaz.
        try:
            with SessionLocal() as db:
                toplam += ButceServisi(db, kullanici_id).yinelenenleri_uret(ay)
        except Exception:
            logger.exception("Yinelenen işlem üretilemedi (kullanici_id=%s)", kullanici_id)
    return toplam


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    while True:
        try:
            logger.info("%s yinelenen işlem oluşturuldu", bir_kez_calistir())
        except Exception:
            logger.exception("Tur başarısız; bir sonraki turda yeniden denenecek")
        time.sleep(BEKLEME_SANIYE)


if __name__ == "__main__":
    main()
