"""401, 403 ve sahiplik (404) testleri."""

import pytest


@pytest.mark.parametrize(
    "yol", ["/hesaplar", "/kategoriler", "/islemler", "/butceler?ay=2026-12",
            "/raporlar/aylik?ay=2026-12", "/yinelenen", "/yonetim/ozet"]
)
def test_girissiz_istek_401(client, yol):
    assert client.get(yol).status_code == 401


# --- Başkasının kaydı: 404 ---


def test_baskasinin_hesabini_guncelleme_404(client, veri, ayse):
    govde = {"ad": "Ele geçirilen", "tur": "banka", "acilisKurus": 10}
    cevap = client.put(f"/hesaplar/{veri['hesap_b']}", headers=ayse, json=govde)
    assert cevap.status_code == 404


def test_baskasinin_hesabini_silme_404(client, veri, ayse, mehmet):
    assert client.delete(f"/hesaplar/{veri['hesap_b']}", headers=ayse).status_code == 404
    assert len(client.get("/hesaplar", headers=mehmet).json()) == 1


def test_baskasinin_islemini_okuma_404(client, veri, ayse):
    assert client.get(f"/islemler/{veri['islem_b']}", headers=ayse).status_code == 404


def test_baskasinin_islemini_guncelleme_404(client, veri, ayse):
    govde = {
        "hesapId": veri["hesap_a"], "kategoriId": veri["market"],
        "tutarKurus": 100, "tarih": "2026-12-06",
    }
    cevap = client.put(f"/islemler/{veri['islem_b']}", headers=ayse, json=govde)
    assert cevap.status_code == 404


def test_baskasinin_islemini_silme_404(client, veri, ayse, mehmet):
    assert client.delete(f"/islemler/{veri['islem_b']}", headers=ayse).status_code == 404
    assert len(client.get("/islemler", headers=mehmet).json()) == 1


@pytest.mark.parametrize(
    ("hesap", "kategori"), [("hesap_b", "market"), ("hesap_a", "ozel_kategori")]
)
def test_baskasinin_hesabina_ya_da_kategorisine_islem_404(client, veri, ayse, hesap, kategori):
    govde = {
        "hesapId": veri[hesap], "kategoriId": veri[kategori],
        "tutarKurus": 100, "tarih": "2026-12-06",
    }
    assert client.post("/islemler", headers=ayse, json=govde).status_code == 404
    cevap = client.put(f"/islemler/{veri['islem_a']}", headers=ayse, json=govde)
    assert cevap.status_code == 404


@pytest.mark.parametrize(
    ("suzgec", "kayit"), [("hesapId", "hesap_b"), ("kategoriId", "ozel_kategori")]
)
def test_baskasinin_kaydiyla_suzme_404(client, veri, ayse, suzgec, kayit):
    cevap = client.get(f"/islemler?{suzgec}={veri[kayit]}", headers=ayse)
    assert cevap.status_code == 404


def test_baskasinin_kategorisine_butce_404(client, veri, ayse):
    govde = {"kategoriId": veri["ozel_kategori"], "ay": "2027-01", "sinirKurus": 50_000}
    assert client.post("/butceler", headers=ayse, json=govde).status_code == 404


@pytest.mark.parametrize(
    ("hesap", "kategori"), [("hesap_b", "market"), ("hesap_a", "ozel_kategori")]
)
def test_baskasinin_hesabina_ya_da_kategorisine_plan_404(client, veri, ayse, hesap, kategori):
    govde = {
        "hesapId": veri[hesap], "kategoriId": veri[kategori],
        "tutarKurus": 100, "gun": 1, "baslangicAyi": "2026-12",
    }
    assert client.post("/yinelenen", headers=ayse, json=govde).status_code == 404


# --- Listelerde yalnız kendi kayıtları ---


def test_hesap_listesi_yalniz_kendi_hesaplari(client, ayse):
    adlar = [hesap["ad"] for hesap in client.get("/hesaplar", headers=ayse).json()]
    assert adlar == ["Ayşe banka"]


def test_islem_listesi_yalniz_kendi_islemleri(client, ayse):
    aciklamalar = [islem["aciklama"] for islem in client.get("/islemler", headers=ayse).json()]
    assert aciklamalar == ["Market alışverişi"]


def test_csv_yalniz_kendi_islemlerini_icerir(client, ayse):
    icerik = client.get("/islemler/csv/disari-aktar", headers=ayse).text
    assert "Market alışverişi" in icerik
    assert "Özel harcama" not in icerik


def test_kategori_listesi_baskasinin_kategorisini_gizler(client, ayse):
    adlar = [kategori["ad"] for kategori in client.get("/kategoriler", headers=ayse).json()]
    assert "Market" in adlar
    assert "Özel kategori" not in adlar


def test_butce_listesi_yalniz_kendi_butceleri(client, veri, ayse):
    butceler = client.get("/butceler?ay=2026-12", headers=ayse).json()
    assert [butce["kategoriAdi"] for butce in butceler] == ["Market"]
    assert veri["butce_b"] not in [butce["id"] for butce in butceler]


def test_rapor_baskasinin_tutarini_icermez(client, ayse):
    rapor = client.get("/raporlar/aylik?ay=2026-12", headers=ayse).json()
    assert rapor["toplamGiderKurus"] == 12_500  # Mehmet'in 75.000 kuruşu yok


# --- Yönetici rolü ---


@pytest.mark.parametrize(
    ("metot", "yol"),
    [("GET", "/yonetim/ozet"), ("GET", "/yonetim/kategoriler"),
     ("POST", "/yonetim/kategoriler"), ("PUT", "/yonetim/kategoriler/1")],
)
def test_normal_kullanici_yonetim_403(client, ayse, metot, yol):
    govde = None if metot == "GET" else {"ad": "Sağlık", "tur": "gider"}
    assert client.request(metot, yol, headers=ayse, json=govde).status_code == 403


def test_yonetim_ozeti_yalniz_sayilari_doner(client, yonetici):
    cevap = client.get("/yonetim/ozet", headers=yonetici)
    assert cevap.json() == {"kullaniciSayisi": 3, "hesapSayisi": 2, "islemSayisi": 2}


def test_yonetici_kullanicinin_islemini_goremez(client, veri, yonetici):
    assert client.get(f"/islemler/{veri['islem_a']}", headers=yonetici).status_code == 404
