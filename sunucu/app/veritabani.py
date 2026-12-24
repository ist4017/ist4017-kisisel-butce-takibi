"""Veritabanı bağlantısı: engine, oturum fabrikası ve ORM taban sınıfı."""

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.ayarlar import get_ayarlar


def sqlite_ayarlarini_uygula(engine_nesnesi: Engine) -> None:
    """Yabancı anahtarları açar ve her transaction'ı BEGIN IMMEDIATE ile başlatır.

    BEGIN IMMEDIATE yazma kilidini baştan alır: "önce sorgula, yoksa ekle"
    adımlarının arasına başka bir transaction giremez.
    """

    @event.listens_for(engine_nesnesi, "connect")
    def _baglanti_ayarlari(dbapi_baglanti, _kayit):
        # pysqlite'ın kendi örtük BEGIN'i kapatılır; BEGIN'i aşağıda biz göndeririz.
        dbapi_baglanti.isolation_level = None
        # SQLite, ON DELETE CASCADE kurallarını yalnız bu ayar açıkken uygular.
        dbapi_baglanti.execute("PRAGMA foreign_keys=ON")

    @event.listens_for(engine_nesnesi, "begin")
    def _begin_immediate_gonder(baglanti):
        baglanti.exec_driver_sql("BEGIN IMMEDIATE")


engine = create_engine(get_ayarlar().database_url)
sqlite_ayarlarini_uygula(engine)


class Base(DeclarativeBase):
    """Tüm ORM modellerinin miras aldığı taban sınıf."""


SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """Her istek için yeni bir Session açar, istek bitince kapatır."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
