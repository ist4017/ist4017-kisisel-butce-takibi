"""CSV dışa/içe aktarma testleri."""

import csv
import io

from app.orm_modeller import IslemDB

BASLIK = "tarih,tur,hesap,kategori,tutar_kurus,aciklama\n"


def yukle(client, basliklar, icerik):
    return client.post(
        "/islemler/csv/ice-aktar",
        headers=basliklar,
        files={"file": ("hareketler.csv", icerik, "text/csv")},
    )


def test_csv_disa_ve_ice_aktarma_metni_bozmaz(client, veri, ayse, oturum_fabrikasi):
    aciklamalar = ['=HYPERLINK("https://example.test")', "'=1+1", "Ahmet'in payı"]
    with oturum_fabrikasi() as db:
        db.get(IslemDB, veri["islem_a"]).aciklama = aciklamalar[0]
        for aciklama in aciklamalar[1:]:
            db.add(
                IslemDB(
                    kullanici_id=veri["ayse"], hesap_id=veri["hesap_a"],
                    kategori_id=veri["market"], tutar_kurus=1_250,
                    tarih="2026-12-05", aciklama=aciklama,
                )
            )
        db.commit()

    aktarilan = client.get("/islemler/csv/disari-aktar", headers=ayse)
    assert aktarilan.headers["content-type"].startswith("text/csv")
    satirlar = list(csv.DictReader(io.StringIO(aktarilan.content.decode("utf-8-sig"))))
    # Formül gibi görünen metinlerin başına ' eklenir, normal metne dokunulmaz.
    assert [satir["aciklama"] for satir in satirlar] == [
        "'" + aciklamalar[0], "'" + aciklamalar[1], aciklamalar[2],
    ]

    cevap = yukle(client, ayse, aktarilan.content)
    assert cevap.status_code == 201 and cevap.json()["aktarilanIslemSayisi"] == 3
    islemler = client.get("/islemler", headers=ayse).json()
    assert sorted(islem["aciklama"] for islem in islemler) == sorted(aciklamalar * 2)


def test_csv_tek_hatali_satir_hepsini_durdurur(client, ayse):
    icerik = BASLIK + (
        "2026-12-05,gider,Ayşe banka,Market,1200,geçerli\n"
        "2026-02-30,gider,Ayşe banka,Market,400,geçersiz tarih\n"
        "2026-12-05,gider,Mehmet banka,Market,400,başkasının hesabı\n"
        "2026-12-05,gider,Ayşe banka,Market,-5,negatif tutar\n"
    )
    cevap = yukle(client, ayse, icerik)
    assert cevap.status_code == 422
    for satir_no in (3, 4, 5):
        assert f"Satır {satir_no}:" in cevap.json()["detail"]
    assert client.get("/islemler", headers=ayse).headers["X-Toplam-Kayit"] == "1"


def test_csv_eksik_sutun_ve_bozuk_dosya_422(client, ayse):
    assert yukle(client, ayse, "tarih,tur\n2026-12-05,gider\n").status_code == 422
    assert yukle(client, ayse, b"\xff\xfe\x00bozuk").status_code == 422
