"""Paylasimli test fiksturleri: her test kendi bellek ici SQLite DB'sini alir."""
import os
os.environ.setdefault("SECRET_KEY", "test-only-secret-key-with-32-bytes-minimum")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.guvenlik import parola_ozeti, token_uret
from app.orm_modeller import ButceDB, HesapDB, IslemDB, KategoriDB, KullaniciDB
from app.main import app
from app.rotalar.auth import giris_hizi_siniri, ip_hizi_siniri
from app.veritabani import Base, get_db


@pytest.fixture
def client():
    giris_hizi_siniri.sifirla()
    ip_hizi_siniri.sifirla()
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")
    TestingSession = sessionmaker(bind=engine, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)
    with TestingSession() as db:
        first = KullaniciDB(kullanici_adi="ayse", sifre_ozeti=parola_ozeti("Ornek123!"), rol="kullanici")
        second = KullaniciDB(kullanici_adi="mehmet", sifre_ozeti=parola_ozeti("Ornek456!"), rol="kullanici")
        admin = KullaniciDB(kullanici_adi="yonetici", sifre_ozeti=parola_ozeti("Admin123!"), rol="yonetici")
        db.add_all([first, second, admin]); db.flush()
        market = KategoriDB(kullanici_id=None, ad="Market", tur="gider")
        salary = KategoriDB(kullanici_id=None, ad="Maas", tur="gelir")
        private_category = KategoriDB(kullanici_id=second.id, ad="Ozel kategori", tur="gider")
        db.add_all([market, salary, private_category]); db.flush()
        account_a = HesapDB(kullanici_id=first.id, ad="Ayse banka", tur="banka", acilis_kurus=100_000)
        account_b = HesapDB(kullanici_id=second.id, ad="Mehmet banka", tur="banka", acilis_kurus=250_000)
        db.add_all([account_a, account_b]); db.flush()
        tx_a = IslemDB(kullanici_id=first.id, hesap_id=account_a.id, kategori_id=market.id,
                       tutar_kurus=12_500, tarih="2026-12-03", aciklama="Market alisverisi")
        tx_b = IslemDB(kullanici_id=second.id, hesap_id=account_b.id, kategori_id=private_category.id,
                       tutar_kurus=75_000, tarih="2026-12-04", aciklama="Ozel harcama")
        budget_a = ButceDB(kullanici_id=first.id, kategori_id=market.id, ay="2026-12", sinir_kurus=30_000)
        budget_b = ButceDB(kullanici_id=second.id, kategori_id=private_category.id, ay="2026-12", sinir_kurus=80_000)
        db.add_all([tx_a, tx_b, budget_a, budget_b]); db.commit()
        ids = {"ayse": first.id, "mehmet": second.id, "yonetici": admin.id,
               "market": market.id, "salary": salary.id, "private_category": private_category.id,
               "account_a": account_a.id, "account_b": account_b.id, "tx_a": tx_a.id,
               "tx_b": tx_b.id, "budget_a": budget_a.id, "budget_b": budget_b.id}

    def override_get_db():
        with TestingSession() as session:
            yield session
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        test_client.ids = ids
        test_client.test_sessions = TestingSession
        test_client.test_engine = engine
        test_client.tokens = {name: token_uret(str(user_id), "yonetici" if name == "yonetici" else "kullanici")
                              for name, user_id in ids.items() if name in ("ayse", "mehmet", "yonetici")}
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def auth(client, username="ayse"):
    return {"Authorization": f"Bearer {client.tokens[username]}"}
