"""SQLAlchemy ORM modelleri: her sınıf bir veritabanı tablosudur."""

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.veritabani import Base


class KullaniciDB(Base):
    __tablename__ = "kullanicilar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_adi: Mapped[str] = mapped_column(String(40), unique=True)
    sifre_ozeti: Mapped[str] = mapped_column(String(255))
    rol: Mapped[str] = mapped_column(String(20), default="kullanici")

    hesaplar: Mapped[list["HesapDB"]] = relationship(
        back_populates="kullanici", cascade="all, delete-orphan"
    )


class HesapDB(Base):
    __tablename__ = "hesaplar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True
    )
    ad: Mapped[str] = mapped_column(String(80))
    tur: Mapped[str] = mapped_column(String(20))
    acilis_kurus: Mapped[int] = mapped_column(CheckConstraint("acilis_kurus >= 0"))

    kullanici: Mapped["KullaniciDB"] = relationship(back_populates="hesaplar")
    islemler: Mapped[list["IslemDB"]] = relationship(
        back_populates="hesap", cascade="all, delete-orphan"
    )


class KategoriDB(Base):
    """`kullanici_id` boşsa kategori varsayılandır ve herkese görünür."""

    __tablename__ = "kategoriler"
    __table_args__ = (
        UniqueConstraint("kullanici_id", "ad", "tur", name="uq_kategori_kullanici_ad_tur"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int | None] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True
    )
    ad: Mapped[str] = mapped_column(String(80))
    tur: Mapped[str] = mapped_column(String(10))

    @property
    def varsayilan(self) -> bool:
        return self.kullanici_id is None


class IslemDB(Base):
    __tablename__ = "islemler"
    # Bir tekrar planı aynı ay için en fazla bir işlem üretebilir.
    __table_args__ = (
        UniqueConstraint("yinelenen_id", "yinelenen_ay", name="uq_yinelenen_islem_ay"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True
    )
    hesap_id: Mapped[int] = mapped_column(
        ForeignKey("hesaplar.id", ondelete="CASCADE"), index=True
    )
    kategori_id: Mapped[int] = mapped_column(
        ForeignKey("kategoriler.id", ondelete="CASCADE"), index=True
    )
    tutar_kurus: Mapped[int] = mapped_column(CheckConstraint("tutar_kurus > 0"))
    tarih: Mapped[str] = mapped_column(String(10), index=True)
    aciklama: Mapped[str] = mapped_column(String(240), default="")
    yinelenen_id: Mapped[int | None] = mapped_column(
        ForeignKey("yinelenen_islemler.id", ondelete="SET NULL")
    )
    yinelenen_ay: Mapped[str | None] = mapped_column(String(7))

    hesap: Mapped["HesapDB"] = relationship(back_populates="islemler")
    kategori: Mapped["KategoriDB"] = relationship()


class ButceDB(Base):
    __tablename__ = "butceler"
    __table_args__ = (
        UniqueConstraint(
            "kullanici_id", "kategori_id", "ay", name="uq_butce_kullanici_kategori_ay"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True
    )
    kategori_id: Mapped[int] = mapped_column(
        ForeignKey("kategoriler.id", ondelete="CASCADE"), index=True
    )
    ay: Mapped[str] = mapped_column(String(7))
    sinir_kurus: Mapped[int] = mapped_column(CheckConstraint("sinir_kurus > 0"))


class YinelenenIslemDB(Base):
    """Her ay kendiliğinden işlem üreten gider planı (kira, abonelik gibi)."""

    __tablename__ = "yinelenen_islemler"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(
        ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True
    )
    hesap_id: Mapped[int] = mapped_column(
        ForeignKey("hesaplar.id", ondelete="CASCADE"), index=True
    )
    kategori_id: Mapped[int] = mapped_column(
        ForeignKey("kategoriler.id", ondelete="CASCADE"), index=True
    )
    tutar_kurus: Mapped[int] = mapped_column(CheckConstraint("tutar_kurus > 0"))
    aciklama: Mapped[str] = mapped_column(String(240), default="")
    gun: Mapped[int] = mapped_column(CheckConstraint("gun BETWEEN 1 AND 31"))
    baslangic_ayi: Mapped[str] = mapped_column(String(7))
    aktif: Mapped[bool] = mapped_column(default=True)

    hesap: Mapped["HesapDB"] = relationship()
    kategori: Mapped["KategoriDB"] = relationship()
