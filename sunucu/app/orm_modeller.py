"""Kisisel butce uygulamasinin iliskisel modeli."""
from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.veritabani import Base


class KullaniciDB(Base):
    __tablename__ = "kullanicilar"
    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_adi: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    sifre_ozeti: Mapped[str] = mapped_column(String(255))
    rol: Mapped[str] = mapped_column(String(20), default="kullanici")
    hesaplar: Mapped[list["HesapDB"]] = relationship(back_populates="kullanici", cascade="all, delete-orphan")


class HesapDB(Base):
    __tablename__ = "hesaplar"
    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True)
    ad: Mapped[str] = mapped_column(String(80))
    tur: Mapped[str] = mapped_column(String(20))
    acilis_kurus: Mapped[int] = mapped_column(Integer, CheckConstraint("acilis_kurus >= 0"))
    kullanici: Mapped[KullaniciDB] = relationship(back_populates="hesaplar")
    islemler: Mapped[list["IslemDB"]] = relationship(back_populates="hesap", cascade="all, delete-orphan")


class KategoriDB(Base):
    __tablename__ = "kategoriler"
    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int | None] = mapped_column(ForeignKey("kullanicilar.id", ondelete="CASCADE"), nullable=True, index=True)
    ad: Mapped[str] = mapped_column(String(80))
    tur: Mapped[str] = mapped_column(String(10), index=True)
    __table_args__ = (UniqueConstraint("kullanici_id", "ad", "tur", name="uq_kategori_kullanici_ad_tur"),)


class IslemDB(Base):
    __tablename__ = "islemler"
    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True)
    hesap_id: Mapped[int] = mapped_column(ForeignKey("hesaplar.id", ondelete="CASCADE"), index=True)
    kategori_id: Mapped[int] = mapped_column(ForeignKey("kategoriler.id", ondelete="CASCADE"), index=True)
    tutar_kurus: Mapped[int] = mapped_column(Integer, CheckConstraint("tutar_kurus > 0"))
    tarih: Mapped[str] = mapped_column(String(10), index=True)
    aciklama: Mapped[str] = mapped_column(String(240), default="")
    yinelenen_id: Mapped[int | None] = mapped_column(
        ForeignKey("yinelenen_islemler.id", ondelete="SET NULL"), nullable=True, index=True)
    yinelenen_ay: Mapped[str | None] = mapped_column(String(7), nullable=True)
    hesap: Mapped[HesapDB] = relationship(back_populates="islemler")
    __table_args__ = (UniqueConstraint("yinelenen_id", "yinelenen_ay", name="uq_yinelenen_islem_ay"),)


class ButceDB(Base):
    __tablename__ = "butceler"
    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True)
    kategori_id: Mapped[int] = mapped_column(ForeignKey("kategoriler.id", ondelete="CASCADE"), index=True)
    ay: Mapped[str] = mapped_column(String(7))
    sinir_kurus: Mapped[int] = mapped_column(Integer, CheckConstraint("sinir_kurus > 0"))
    __table_args__ = (UniqueConstraint("kullanici_id", "kategori_id", "ay", name="uq_butce_kullanici_kategori_ay"),)


class YinelenenIslemDB(Base):
    __tablename__ = "yinelenen_islemler"
    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True)
    hesap_id: Mapped[int] = mapped_column(ForeignKey("hesaplar.id", ondelete="CASCADE"), index=True)
    kategori_id: Mapped[int] = mapped_column(ForeignKey("kategoriler.id", ondelete="CASCADE"), index=True)
    tutar_kurus: Mapped[int] = mapped_column(Integer, CheckConstraint("tutar_kurus > 0"))
    aciklama: Mapped[str] = mapped_column(String(240), default="")
    gun: Mapped[int] = mapped_column(Integer, CheckConstraint("gun BETWEEN 1 AND 31"))
    baslangic_ayi: Mapped[str] = mapped_column(String(7))
    aktif: Mapped[bool] = mapped_column(default=True)
