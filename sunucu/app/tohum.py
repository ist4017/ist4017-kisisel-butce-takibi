"""Demo verisi yükleyen tohumlama betiği; tekrar çalıştırılabilir.

Çalıştırma: `python -m app.tohum`
"""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.guvenlik import sifre_ozetle
from app.orm_modeller import ButceDB, HesapDB, IslemDB, KategoriDB, KullaniciDB
from app.veritabani import Base, SessionLocal, engine

VARSAYILAN_KATEGORILER = [
    ("Maaş", "gelir"),
    ("Burs", "gelir"),
    ("Diğer gelir", "gelir"),
    ("Market", "gider"),
    ("Kira", "gider"),
    ("Ulaşım", "gider"),
    ("Faturalar", "gider"),
    ("Eğlence", "gider"),
]

DEMO_KULLANICILAR = [
    ("yonetici", "Yonetici123!", "yonetici"),
    ("ogrenci1", "Ogrenci123!", "kullanici"),
    ("ogrenci2", "Ogrenci456!", "kullanici"),
]


def kategorileri_ekle(db: Session) -> dict[str, KategoriDB]:
    kategoriler = {}
    for ad, tur in VARSAYILAN_KATEGORILER:
        kategori = db.scalar(
            select(KategoriDB).where(
                KategoriDB.kullanici_id.is_(None), KategoriDB.ad == ad, KategoriDB.tur == tur
            )
        )
        if kategori is None:
            kategori = KategoriDB(kullanici_id=None, ad=ad, tur=tur)
            db.add(kategori)
        kategoriler[ad] = kategori
    db.flush()  # commit beklemeden id'ler atansın
    return kategoriler


def kullanicilari_ekle(db: Session) -> dict[str, KullaniciDB]:
    kullanicilar = {}
    for kullanici_adi, sifre, rol in DEMO_KULLANICILAR:
        kullanici = db.scalar(
            select(KullaniciDB).where(KullaniciDB.kullanici_adi == kullanici_adi)
        )
        if kullanici is None:
            kullanici = KullaniciDB(
                kullanici_adi=kullanici_adi, sifre_ozeti=sifre_ozetle(sifre), rol=rol
            )
            db.add(kullanici)
        kullanicilar[kullanici_adi] = kullanici
    db.flush()
    return kullanicilar


def butce_verisi_ekle(
    db: Session,
    kullanici: KullaniciDB,
    hesap_adi: str,
    acilis_kurus: int,
    islemler: list[tuple[KategoriDB, int, str]],
    market: KategoriDB,
    market_siniri_kurus: int,
) -> None:
    """Hesabı olmayan demo kullanıcısına bir hesap, birkaç işlem ve bir bütçe ekler."""
    if db.scalar(select(HesapDB).where(HesapDB.kullanici_id == kullanici.id)) is not None:
        return
    ay = date.today().strftime("%Y-%m")
    hesap = HesapDB(
        kullanici_id=kullanici.id, ad=hesap_adi, tur="banka", acilis_kurus=acilis_kurus
    )
    db.add(hesap)
    db.flush()
    for kategori, tutar_kurus, gun in islemler:
        db.add(
            IslemDB(
                kullanici_id=kullanici.id,
                hesap_id=hesap.id,
                kategori_id=kategori.id,
                tutar_kurus=tutar_kurus,
                tarih=f"{ay}-{gun}",
                aciklama=kategori.ad,
            )
        )
    db.add(
        ButceDB(
            kullanici_id=kullanici.id,
            kategori_id=market.id,
            ay=ay,
            sinir_kurus=market_siniri_kurus,
        )
    )


def tohum_verisi_ekle() -> None:
    with SessionLocal() as db:
        kategoriler = kategorileri_ekle(db)
        kullanicilar = kullanicilari_ekle(db)
        butce_verisi_ekle(
            db,
            kullanicilar["ogrenci1"],
            hesap_adi="Vadesiz hesap",
            acilis_kurus=185_000,
            islemler=[
                (kategoriler["Maaş"], 95_000, "01"),
                (kategoriler["Kira"], 60_000, "02"),
                (kategoriler["Market"], 18_500, "03"),
                (kategoriler["Ulaşım"], 5_200, "04"),
            ],
            market=kategoriler["Market"],
            market_siniri_kurus=30_000,
        )
        butce_verisi_ekle(
            db,
            kullanicilar["ogrenci2"],
            hesap_adi="Birikim hesabı",
            acilis_kurus=650_000,
            islemler=[
                (kategoriler["Maaş"], 145_000, "02"),
                (kategoriler["Market"], 7_600, "04"),
            ],
            market=kategoriler["Market"],
            market_siniri_kurus=25_000,
        )
        db.commit()
    print("Demo verisi hazır: yonetici, ogrenci1, ogrenci2")


if __name__ == "__main__":
    Base.metadata.create_all(engine)
    tohum_verisi_ekle()
