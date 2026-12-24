"""Gelir/gider işlemleri ve CSV aktarımı."""

import csv
import io
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response, UploadFile

from app.bagimliliklar import butce_servisi
from app.modeller import IslemCiktisi, IslemGirdisi, IslemTuru
from app.servis import CSV_SUTUNLARI, ButceServisi

router = APIRouter(prefix="/islemler", tags=["İşlemler"])

CSV_BOYUT_SINIRI_BAYT = 5_000_000


@router.get("/csv/disari-aktar")
def csv_disari_aktar(servis: ButceServisi = Depends(butce_servisi)) -> Response:
    dosya = io.StringIO(newline="")
    yazici = csv.DictWriter(dosya, fieldnames=CSV_SUTUNLARI)
    yazici.writeheader()
    yazici.writerows(servis.csv_satirlari())
    return Response(
        # utf-8-sig, Excel'in Türkçe harfleri doğru okuması için dosyanın başına BOM ekler.
        content=dosya.getvalue().encode("utf-8-sig"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=butce-islemleri.csv"},
    )


@router.post("/csv/ice-aktar", status_code=201)
def csv_ice_aktar(file: UploadFile, servis: ButceServisi = Depends(butce_servisi)):
    icerik = file.file.read(CSV_BOYUT_SINIRI_BAYT + 1)
    if len(icerik) > CSV_BOYUT_SINIRI_BAYT:
        raise HTTPException(status_code=413, detail="CSV dosyası en fazla 5 MB olabilir")
    try:
        okuyucu = csv.DictReader(io.StringIO(icerik.decode("utf-8-sig"), newline=""))
        satirlar = list(okuyucu)
    except (UnicodeDecodeError, csv.Error):
        raise HTTPException(
            status_code=422, detail="CSV okunamadı; dosya UTF-8 kodlamalı olmalı"
        ) from None
    if not set(CSV_SUTUNLARI).issubset(okuyucu.fieldnames or []):
        raise HTTPException(
            status_code=422, detail=f"Gerekli sütunlar: {', '.join(CSV_SUTUNLARI)}"
        )
    return {"aktarilanIslemSayisi": servis.csv_ice_aktar(satirlar)}


@router.get("", response_model=list[IslemCiktisi])
def islem_liste(
    response: Response,
    baslangic: date | None = None,
    bitis: date | None = None,
    hesap_id: int | None = Query(default=None, alias="hesapId"),
    kategori_id: int | None = Query(default=None, alias="kategoriId"),
    tur: IslemTuru | None = None,
    sayfa: int = Query(default=1, ge=1),
    boyut: int = Query(default=20, ge=1, le=100),
    servis: ButceServisi = Depends(butce_servisi),
):
    """Süzgeçlere uyan işlemleri sayfalı döner; toplam sayı X-Toplam-Kayit başlığındadır."""
    islemler, toplam = servis.islemler(
        baslangic=baslangic.isoformat() if baslangic else None,
        bitis=bitis.isoformat() if bitis else None,
        hesap_id=hesap_id,
        kategori_id=kategori_id,
        tur=tur,
        sayfa=sayfa,
        boyut=boyut,
    )
    response.headers["X-Toplam-Kayit"] = str(toplam)
    return islemler


@router.post("", response_model=IslemCiktisi, status_code=201)
def islem_olustur(veri: IslemGirdisi, servis: ButceServisi = Depends(butce_servisi)):
    return servis.islem_ekle(veri)


@router.get("/{islem_id}", response_model=IslemCiktisi)
def islem_detay(islem_id: int, servis: ButceServisi = Depends(butce_servisi)):
    return servis.islem_getir(islem_id)


@router.put("/{islem_id}", response_model=IslemCiktisi)
def islem_guncelle(
    islem_id: int, veri: IslemGirdisi, servis: ButceServisi = Depends(butce_servisi)
):
    return servis.islem_guncelle(islem_id, veri)


@router.delete("/{islem_id}", status_code=204)
def islem_sil(islem_id: int, servis: ButceServisi = Depends(butce_servisi)) -> None:
    servis.islem_sil(islem_id)
