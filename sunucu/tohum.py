"""Tekrar calistirilabilir yerel demo verisi olusturucu.

Yalnizca gelistirme icin kullanin. Varsayilan sifreler README'de yazili.
"""
from datetime import date
from sqlalchemy import select

from app.guvenlik import parola_ozeti
from app.orm_modeller import ButceDB, HesapDB, IslemDB, KategoriDB, KullaniciDB
from app.veritabani import Base, SessionLocal, engine

Base.metadata.create_all(bind=engine)

with SessionLocal() as db:
    defaults = [
        ("Maas", "gelir"), ("Diger gelir", "gelir"),
        ("Market", "gider"), ("Kira", "gider"), ("Ulasim", "gider"),
        ("Faturalar", "gider"), ("Eglence", "gider"),
    ]
    for name, kind in defaults:
        if not db.scalar(select(KategoriDB.id).where(KategoriDB.kullanici_id.is_(None),
                KategoriDB.ad == name, KategoriDB.tur == kind)):
            db.add(KategoriDB(kullanici_id=None, ad=name, tur=kind))
    db.flush()

    demos = [("yonetici", "Yonetici123!", "yonetici"),
             ("ogrenci1", "Ogrenci123!", "kullanici"),
             ("ogrenci2", "Ogrenci456!", "kullanici")]
    users = {}
    for username, password, role in demos:
        user = db.scalar(select(KullaniciDB).where(KullaniciDB.kullanici_adi == username))
        if user is None:
            user = KullaniciDB(kullanici_adi=username, sifre_ozeti=parola_ozeti(password), rol=role)
            db.add(user)
            db.flush()
        users[username] = user

    category_ids = {(row.ad, row.tur): row.id for row in db.scalars(
        select(KategoriDB).where(KategoriDB.kullanici_id.is_(None))).all()}
    demo_month = date.today().strftime("%Y-%m")

    def add_demo(username: str, account_name: str, opening: int, rows: list[tuple[str, str, int, str]], budget: int):
        user = users[username]
        if db.scalar(select(HesapDB.id).where(HesapDB.kullanici_id == user.id)):
            return
        account = HesapDB(kullanici_id=user.id, ad=account_name, tur="banka", acilis_kurus=opening)
        db.add(account)
        db.flush()
        for category_name, category_type, cents, day in rows:
            db.add(IslemDB(kullanici_id=user.id, hesap_id=account.id,
                kategori_id=category_ids[(category_name, category_type)], tutar_kurus=cents,
                tarih=f"{demo_month}-{day}", aciklama=category_name))
        db.add(ButceDB(kullanici_id=user.id, kategori_id=category_ids[("Market", "gider")],
                       ay=demo_month, sinir_kurus=budget))

    add_demo("ogrenci1", "Vadesiz hesap", 185000,
             [("Maas", "gelir", 95000, "01"), ("Kira", "gider", 60000, "02"),
              ("Market", "gider", 18500, "03"), ("Ulasim", "gider", 5200, "04")], 30000)
    add_demo("ogrenci2", "Birikim hesabi", 650000,
             [("Maas", "gelir", 145000, "02"), ("Market", "gider", 7600, "04")], 25000)
    db.commit()

print(f"Demo verisi hazir ({demo_month}): yonetici, ogrenci1 ve ogrenci2")
