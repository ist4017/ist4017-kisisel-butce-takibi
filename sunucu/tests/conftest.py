"""Ortak pytest fixture'ları: her test temiz, bellekte kurulu bir veritabanıyla başlar."""

import os

# app içe aktarılmadan önce ayarlanır; testler geliştirme veritabanına (butce.db) dokunmaz.
os.environ["SECRET_KEY"] = "yalniz-testlerde-kullanilan-32-karakterlik-anahtar"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.guvenlik import sifre_ozetle, token_uret
from app.hiz_siniri import hiz_siniri_deposu
from app.main import app
from app.orm_modeller import ButceDB, HesapDB, IslemDB, KategoriDB, KullaniciDB
from app.veritabani import Base, get_db, sqlite_ayarlarini_uygula


@pytest.fixture
def test_engine():
    """StaticPool, bütün oturumların aynı `:memory:` veritabanını paylaşmasını sağlar."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    sqlite_ayarlarini_uygula(engine)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def oturum_fabrikasi(test_engine):
    return sessionmaker(bind=test_engine, expire_on_commit=False)


@pytest.fixture(scope="session")
def sifre_ozetleri():
    """bcrypt bilerek yavaştır; özetler test oturumu başına bir kez hesaplanır."""
    return {
        "ayse": sifre_ozetle("Ornek123!"),
        "mehmet": sifre_ozetle("Ornek456!"),
        "yonetici": sifre_ozetle("Admin123!"),
    }


@pytest.fixture
def veri(oturum_fabrikasi, sifre_ozetleri):
    """İki kullanıcı ve bir yönetici; sahiplik testleri için ikisinin de kendi verisi vardır."""
    with oturum_fabrikasi() as db:
        ayse = KullaniciDB(kullanici_adi="ayse", sifre_ozeti=sifre_ozetleri["ayse"])
        mehmet = KullaniciDB(kullanici_adi="mehmet", sifre_ozeti=sifre_ozetleri["mehmet"])
        yonetici = KullaniciDB(
            kullanici_adi="yonetici", sifre_ozeti=sifre_ozetleri["yonetici"], rol="yonetici"
        )
        db.add_all([ayse, mehmet, yonetici])
        db.flush()

        market = KategoriDB(kullanici_id=None, ad="Market", tur="gider")
        maas = KategoriDB(kullanici_id=None, ad="Maaş", tur="gelir")
        ozel_kategori = KategoriDB(kullanici_id=mehmet.id, ad="Özel kategori", tur="gider")
        db.add_all([market, maas, ozel_kategori])
        db.flush()

        hesap_a = HesapDB(kullanici_id=ayse.id, ad="Ayşe banka", tur="banka", acilis_kurus=100_000)
        hesap_b = HesapDB(
            kullanici_id=mehmet.id, ad="Mehmet banka", tur="banka", acilis_kurus=250_000
        )
        db.add_all([hesap_a, hesap_b])
        db.flush()

        islem_a = IslemDB(
            kullanici_id=ayse.id, hesap_id=hesap_a.id, kategori_id=market.id,
            tutar_kurus=12_500, tarih="2026-12-03", aciklama="Market alışverişi",
        )
        islem_b = IslemDB(
            kullanici_id=mehmet.id, hesap_id=hesap_b.id, kategori_id=ozel_kategori.id,
            tutar_kurus=75_000, tarih="2026-12-04", aciklama="Özel harcama",
        )
        butce_a = ButceDB(
            kullanici_id=ayse.id, kategori_id=market.id, ay="2026-12", sinir_kurus=30_000
        )
        butce_b = ButceDB(
            kullanici_id=mehmet.id, kategori_id=ozel_kategori.id, ay="2026-12", sinir_kurus=80_000
        )
        db.add_all([islem_a, islem_b, butce_a, butce_b])
        db.commit()

        return {
            "ayse": ayse.id,
            "market": market.id,
            "maas": maas.id,
            "ozel_kategori": ozel_kategori.id,
            "hesap_a": hesap_a.id,
            "hesap_b": hesap_b.id,
            "islem_a": islem_a.id,
            "islem_b": islem_b.id,
            "butce_b": butce_b.id,
            "basliklar": {
                kullanici.kullanici_adi: {"Authorization": f"Bearer {token_uret(kullanici)}"}
                for kullanici in (ayse, mehmet, yonetici)
            },
        }


@pytest.fixture
def client(oturum_fabrikasi, veri):
    def get_db_gecersiz_kil():
        db = oturum_fabrikasi()
        try:
            yield db
        finally:
            db.close()

    hiz_siniri_deposu.clear()
    app.dependency_overrides[get_db] = get_db_gecersiz_kil
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def ayse(veri):
    return veri["basliklar"]["ayse"]


@pytest.fixture
def mehmet(veri):
    return veri["basliklar"]["mehmet"]


@pytest.fixture
def yonetici(veri):
    return veri["basliklar"]["yonetici"]
