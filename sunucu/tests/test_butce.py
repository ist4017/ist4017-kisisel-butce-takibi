"""Hesap, kategori, işlem, bütçe ve rapor testleri."""

import pytest
from sqlalchemy import event, func, select

from app.orm_modeller import IslemDB, YinelenenIslemDB
from app.servis import ButceServisi


def islem_govdesi(veri, **degisen):
    return {
        "hesapId": veri["hesap_a"], "kategoriId": veri["market"],
        "tutarKurus": 1_000, "tarih": "2026-12-10", **degisen,
    }


def test_saglik(client):
    assert client.get("/saglik").json() == {"durum": "calisiyor"}


def test_guvenlik_basliklari_eklenir(client):
    basliklar = client.get("/saglik").headers
    assert basliklar["X-Content-Type-Options"] == "nosniff"
    assert basliklar["X-Frame-Options"] == "DENY"
    assert basliklar["Referrer-Policy"] == "strict-origin-when-cross-origin"


# --- Hesaplar ---


def test_bakiye_acilis_arti_gelir_eksi_gider(client, veri, ayse):
    gelir = islem_govdesi(veri, kategoriId=veri["maas"], tutarKurus=5_000)
    assert client.post("/islemler", headers=ayse, json=gelir).status_code == 201
    hesap = client.get("/hesaplar", headers=ayse).json()[0]
    assert hesap["bakiyeKurus"] == 100_000 - 12_500 + 5_000


def test_hesap_ekleme_ve_guncelleme(client, ayse):
    hesap = client.post(
        "/hesaplar", headers=ayse, json={"ad": "Cüzdan", "tur": "nakit", "acilisKurus": 0}
    )
    assert hesap.status_code == 201 and hesap.json()["bakiyeKurus"] == 0
    guncel = client.put(
        f"/hesaplar/{hesap.json()['id']}",
        headers=ayse,
        json={"ad": "Cep", "tur": "nakit", "acilisKurus": 500},
    )
    assert guncel.json()["ad"] == "Cep" and guncel.json()["bakiyeKurus"] == 500


def test_hesap_silinince_islemleri_de_silinir(client, veri, ayse, oturum_fabrikasi):
    plan = {
        "hesapId": veri["hesap_a"], "kategoriId": veri["market"],
        "tutarKurus": 8_000, "gun": 3, "baslangicAyi": "2027-01",
    }
    assert client.post("/yinelenen", headers=ayse, json=plan).status_code == 201
    assert client.delete(f"/hesaplar/{veri['hesap_a']}", headers=ayse).status_code == 204
    with oturum_fabrikasi() as db:
        for model in (IslemDB, YinelenenIslemDB):
            stmt = select(func.count()).select_from(model).where(model.hesap_id == veri["hesap_a"])
            assert db.scalar(stmt) == 0


# --- Kategoriler ---


def test_kullanici_kendi_kategorisini_ekler(client, veri, ayse, mehmet):
    cevap = client.post("/kategoriler", headers=ayse, json={"ad": "Hobi", "tur": "gider"})
    assert cevap.status_code == 201
    assert cevap.json()["kullaniciId"] == veri["ayse"]
    assert cevap.json()["varsayilan"] is False
    adlar = [kategori["ad"] for kategori in client.get("/kategoriler", headers=mehmet).json()]
    assert "Hobi" not in adlar


def test_ayni_kategori_409(client, ayse):
    govde = {"ad": "Hobi", "tur": "gider"}
    assert client.post("/kategoriler", headers=ayse, json=govde).status_code == 201
    assert client.post("/kategoriler", headers=ayse, json=govde).status_code == 409


def test_yonetici_varsayilan_kategori_ekler(client, yonetici):
    govde = {"ad": "Sağlık", "tur": "gider"}
    cevap = client.post("/yonetim/kategoriler", headers=yonetici, json=govde)
    assert cevap.status_code == 201 and cevap.json()["varsayilan"] is True
    assert client.post("/yonetim/kategoriler", headers=yonetici, json=govde).status_code == 409


def test_varsayilan_kategori_var_olan_ada_cevrilemez_409(client, yonetici):
    kira = client.post("/yonetim/kategoriler", headers=yonetici, json={"ad": "Kira", "tur": "gider"})
    yol = f"/yonetim/kategoriler/{kira.json()['id']}"
    cakisan = client.put(yol, headers=yonetici, json={"ad": "Market", "tur": "gider"})
    assert cakisan.status_code == 409
    yeni_ad = client.put(yol, headers=yonetici, json={"ad": "Ev kirası", "tur": "gider"})
    assert yeni_ad.status_code == 200 and yeni_ad.json()["ad"] == "Ev kirası"


def test_kullanilmis_kategorinin_turu_degistirilemez_409(client, veri, yonetici):
    cevap = client.put(
        f"/yonetim/kategoriler/{veri['market']}",
        headers=yonetici,
        json={"ad": "Market", "tur": "gelir"},
    )
    assert cevap.status_code == 409


# --- İşlemler ---


def test_islem_guncelleme_kategori_adini_da_yeniler(client, veri, ayse):
    cevap = client.put(
        f"/islemler/{veri['islem_a']}",
        headers=ayse,
        json=islem_govdesi(veri, kategoriId=veri["maas"]),
    )
    assert cevap.status_code == 200
    assert cevap.json()["kategoriAdi"] == "Maaş" and cevap.json()["tur"] == "gelir"


@pytest.mark.parametrize(
    "degisen", [{"tutarKurus": 0}, {"tutarKurus": -5}, {"tarih": "2026-02-30"}]
)
def test_gecersiz_islem_422(client, veri, ayse, degisen):
    cevap = client.post("/islemler", headers=ayse, json=islem_govdesi(veri, **degisen))
    assert cevap.status_code == 422


def test_islem_suzgecleri(client, veri, ayse):
    gelir = islem_govdesi(veri, kategoriId=veri["maas"])
    client.post("/islemler", headers=ayse, json=gelir)

    def adet(sorgu):
        return len(client.get(f"/islemler?{sorgu}", headers=ayse).json())

    assert adet("baslangic=2026-12-04") == 1
    assert adet("bitis=2026-12-03") == 1
    assert adet("tur=gelir") == 1
    assert adet(f"kategoriId={veri['market']}") == 1
    assert adet(f"hesapId={veri['hesap_a']}") == 2
    assert client.get("/islemler?baslangic=2026-02-30", headers=ayse).status_code == 422


def test_islem_sayfalama_yeniden_eskiye(client, veri, ayse):
    for gun in ("11", "12"):
        client.post("/islemler", headers=ayse, json=islem_govdesi(veri, tarih=f"2026-12-{gun}"))
    birinci = client.get("/islemler?sayfa=1&boyut=2", headers=ayse)
    ikinci = client.get("/islemler?sayfa=2&boyut=2", headers=ayse)
    assert [islem["tarih"] for islem in birinci.json()] == ["2026-12-12", "2026-12-11"]
    assert [islem["tarih"] for islem in ikinci.json()] == ["2026-12-03"]
    assert birinci.headers["X-Toplam-Kayit"] == "3"


# --- Bütçeler ve rapor ---


def test_ayni_kategori_ve_aya_ikinci_butce_409(client, veri, ayse):
    govde = {"kategoriId": veri["market"], "ay": "2026-12", "sinirKurus": 50_000}
    assert client.post("/butceler", headers=ayse, json=govde).status_code == 409
    govde["ay"] = "2027-01"
    assert client.post("/butceler", headers=ayse, json=govde).status_code == 201


def test_gelir_kategorisine_butce_422(client, veri, ayse):
    govde = {"kategoriId": veri["maas"], "ay": "2026-12", "sinirKurus": 50_000}
    assert client.post("/butceler", headers=ayse, json=govde).status_code == 422


def test_rapor_toplamlari_ve_butce_yuzdesi(client, veri, ayse):
    client.post(
        "/islemler",
        headers=ayse,
        json=islem_govdesi(veri, kategoriId=veri["maas"], tutarKurus=40_000),
    )
    # Ayın son günü rapora girer, sonraki ayın ilk günü girmez.
    client.post("/islemler", headers=ayse, json=islem_govdesi(veri, tarih="2026-12-31"))
    client.post("/islemler", headers=ayse, json=islem_govdesi(veri, tarih="2027-01-01"))

    rapor = client.get("/raporlar/aylik?ay=2026-12", headers=ayse).json()
    assert rapor["toplamGelirKurus"] == 40_000
    assert rapor["toplamGiderKurus"] == 13_500
    assert rapor["netKurus"] == 26_500
    assert rapor["kategoriler"] == [
        {
            "kategoriId": veri["market"], "kategoriAdi": "Market",
            "harcananKurus": 13_500, "butceKurus": 30_000, "yuzde": 45,
        }
    ]


def test_rapor_tek_sql_sorgusuyla_hesaplanir(client, veri, test_engine, oturum_fabrikasi):
    sorgular = []

    def sorguyu_kaydet(_baglanti, _imlec, ifade, *_):
        if ifade.startswith("SELECT"):
            sorgular.append(ifade)

    event.listen(test_engine, "before_cursor_execute", sorguyu_kaydet)
    with oturum_fabrikasi() as db:
        rapor = ButceServisi(db, veri["ayse"]).aylik_rapor("2026-12")
    assert rapor["toplam_gider_kurus"] == 12_500
    assert len(sorgular) == 1


@pytest.mark.parametrize("ay", ["2026-13", "2026-1", "0000-01", "abc"])
def test_gecersiz_ay_422(client, ayse, ay):
    assert client.get(f"/raporlar/aylik?ay={ay}", headers=ayse).status_code == 422
    assert client.get(f"/butceler?ay={ay}", headers=ayse).status_code == 422
    assert client.post(f"/yinelenen/uret?ay={ay}", headers=ayse).status_code == 422


def test_son_gecerli_ay_hata_vermez(client, ayse):
    assert client.get("/raporlar/aylik?ay=9999-12", headers=ayse).status_code == 200
