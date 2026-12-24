"""Kayıt, giriş, hız sınırı ve hesap silme testleri."""

import pytest
from sqlalchemy import func, select

from app.orm_modeller import ButceDB, HesapDB, IslemDB, KategoriDB, YinelenenIslemDB


def giris(client, kullanici_adi, sifre):
    return client.post("/auth/token", data={"username": kullanici_adi, "password": sifre})


def test_kayit_normal_kullanici_olusturur(client):
    cevap = client.post("/auth/kayit", json={"kullaniciAdi": "yeni", "sifre": "YeniSifre123"})
    assert cevap.status_code == 201
    assert cevap.json()["rol"] == "kullanici"
    assert "sifre" not in cevap.text.lower()


def test_kayitta_rol_gonderilse_de_yonetici_olunamaz(client):
    cevap = client.post(
        "/auth/kayit",
        json={"kullaniciAdi": "yeni", "sifre": "YeniSifre123", "rol": "yonetici"},
    )
    assert cevap.json()["rol"] == "kullanici"


def test_ayni_kullanici_adi_409(client):
    cevap = client.post("/auth/kayit", json={"kullaniciAdi": "ayse", "sifre": "YeniSifre123"})
    assert cevap.status_code == 409


def test_72_bayti_asan_sifre_422(client):
    # 40 karakter ama UTF-8'de 80 bayt: bcrypt'in 72 baytlık sınırını aşar.
    cevap = client.post("/auth/kayit", json={"kullaniciAdi": "yeni", "sifre": "ş" * 40})
    assert cevap.status_code == 422
    assert giris(client, "ayse", "ş" * 40).status_code == 401


def test_giris_bearer_token_doner(client):
    cevap = giris(client, "ayse", "Ornek123!")
    assert cevap.status_code == 200
    assert cevap.json()["token_type"] == "bearer"


def test_yanlis_sifre_401(client):
    assert giris(client, "ayse", "yanlis").status_code == 401


def test_bozuk_token_401(client):
    cevap = client.get("/hesaplar", headers={"Authorization": "Bearer bozuk.token.degeri"})
    assert cevap.status_code == 401


def test_hiz_siniri_altinci_denemede_429(client):
    for _ in range(5):
        assert giris(client, "ayse", "yanlis").status_code == 401
    cevap = giris(client, "ayse", "yanlis")
    assert cevap.status_code == 429
    assert int(cevap.headers["Retry-After"]) > 0


def test_hiz_siniri_farkli_kullanici_adlariyla_asilamaz(client):
    kodlar = [giris(client, f"kullanici{i}", "yanlis").status_code for i in range(6)]
    assert kodlar == [401] * 5 + [429]


def test_hesap_silme_girissiz_401(client):
    assert client.delete("/auth/ben").status_code == 401


@pytest.mark.parametrize("model", [HesapDB, IslemDB, ButceDB, KategoriDB, YinelenenIslemDB])
def test_hesap_silinince_butun_kisisel_veri_silinir(client, veri, ayse, mehmet, oturum_fabrikasi, model):
    client.post("/kategoriler", headers=ayse, json={"ad": "Hobi", "tur": "gider"})
    client.post(
        "/yinelenen",
        headers=ayse,
        json={
            "hesapId": veri["hesap_a"], "kategoriId": veri["market"],
            "tutarKurus": 100, "gun": 1, "baslangicAyi": "2026-12",
        },
    )

    assert client.delete("/auth/ben", headers=ayse).status_code == 204
    # Silinen kullanıcının eski token'ı da artık geçersizdir.
    assert client.get("/hesaplar", headers=ayse).status_code == 401
    assert len(client.get("/hesaplar", headers=mehmet).json()) == 1
    with oturum_fabrikasi() as db:
        kalan = db.scalar(
            select(func.count()).select_from(model).where(model.kullanici_id == veri["ayse"])
        )
    assert kalan == 0
