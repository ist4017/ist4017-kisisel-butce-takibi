"""Yinelenen işlem planı ve worker testleri."""

from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app import worker
from app.orm_modeller import IslemDB


@pytest.fixture
def plan(client, veri, ayse):
    cevap = client.post(
        "/yinelenen",
        headers=ayse,
        json={
            "hesapId": veri["hesap_a"], "kategoriId": veri["market"],
            "tutarKurus": 18_000, "aciklama": "Kira", "gun": 31, "baslangicAyi": "2026-01",
        },
    )
    assert cevap.status_code == 201
    return cevap.json()


def uret(client, basliklar, ay):
    cevap = client.post(f"/yinelenen/uret?ay={ay}", headers=basliklar)
    return cevap.json()["olusturulanIslemSayisi"]


def test_ayni_ay_icin_tek_islem_uretilir(client, ayse, plan, oturum_fabrikasi):
    assert uret(client, ayse, "2026-02") == 1
    assert uret(client, ayse, "2026-02") == 0
    with oturum_fabrikasi() as db:
        islem = db.scalar(select(IslemDB).where(IslemDB.yinelenen_ay == "2026-02"))
    # 31. gün, şubatın son gününe alınır.
    assert islem.tarih == "2026-02-28" and islem.tutar_kurus == 18_000


def test_baslangictan_onceki_ay_uretilmez(client, ayse, plan):
    assert uret(client, ayse, "2025-12") == 0


def test_unique_kisiti_ayni_ayi_ikinci_kez_reddeder(client, veri, plan, oturum_fabrikasi):
    def kopya():
        return IslemDB(
            kullanici_id=veri["ayse"], hesap_id=veri["hesap_a"], kategori_id=veri["market"],
            tutar_kurus=1, tarih="2026-03-01", yinelenen_id=plan["id"], yinelenen_ay="2026-03",
        )

    with oturum_fabrikasi() as db:
        db.add_all([kopya(), kopya()])
        with pytest.raises(IntegrityError):
            db.commit()


def test_plan_baskasina_gorunmez_ve_durdurulamaz(client, ayse, mehmet, plan):
    assert client.get("/yinelenen", headers=mehmet).json() == []
    assert client.delete(f"/yinelenen/{plan['id']}", headers=mehmet).status_code == 404
    assert client.get("/yinelenen", headers=ayse).json()[0]["aktif"] is True


def test_durdurulan_plan_islem_uretmez(client, ayse, plan):
    assert client.delete(f"/yinelenen/{plan['id']}", headers=ayse).status_code == 204
    assert client.get("/yinelenen", headers=ayse).json()[0]["aktif"] is False
    assert uret(client, ayse, "2026-02") == 0


def test_worker_bu_ayin_islemini_uretir(client, plan, oturum_fabrikasi, monkeypatch):
    monkeypatch.setattr(worker, "SessionLocal", oturum_fabrikasi)
    assert worker.bir_kez_calistir() == 1
    assert worker.bir_kez_calistir() == 0
    with oturum_fabrikasi() as db:
        ay = db.scalar(select(IslemDB.yinelenen_ay).where(IslemDB.yinelenen_id == plan["id"]))
    assert ay == date.today().strftime("%Y-%m")
