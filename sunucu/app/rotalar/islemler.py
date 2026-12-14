"""Gelir ve gider kayitlari ve CSV aktarimi."""
import csv
import io
from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from app.bagimliliklar import butce_servisi
from app.modeller import IslemCiktisi, IslemGirdisi
from app.servis import ButceServisi

router = APIRouter(prefix="/islemler", tags=["Islemler"])


def _tablo_metni_guvenli(value: str) -> str:
    dangerous = ("=", "+", "-", "@")
    if value.startswith("'") and value[1:].lstrip(" \t\r\n").startswith(dangerous):
        return "'" + value
    if value.lstrip(" \t\r\n").startswith(dangerous):
        return "'" + value
    return value


@router.get("/csv/disari-aktar")
def csv_disari_aktar(s: ButceServisi = Depends(butce_servisi)):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=["tarih", "tur", "hesap", "kategori", "tutar_kurus", "aciklama"])
    writer.writeheader()
    for row in s.csv_islemleri():
        for field in ("hesap", "kategori", "aciklama"):
            row[field] = _tablo_metni_guvenli(row[field])
        writer.writerow(row)
    payload = ("\ufeff" + buffer.getvalue()).encode("utf-8")
    return Response(content=payload, media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=butce-islemleri.csv"})


@router.post("/csv/ice-aktar", status_code=status.HTTP_201_CREATED)
async def csv_ice_aktar(file: UploadFile = File(...), s: ButceServisi = Depends(butce_servisi)):
    content = await file.read(5 * 1024 * 1024 + 1)
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="CSV dosyasi en fazla 5 MB olabilir")
    try:
        text = content.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        expected = {"tarih", "tur", "hesap", "kategori", "tutar_kurus", "aciklama"}
        if not reader.fieldnames or not expected.issubset(set(reader.fieldnames)):
            raise ValueError("Gerekli sutunlar: tarih,tur,hesap,kategori,tutar_kurus,aciklama")
        rows = list(reader)
    except (UnicodeDecodeError, csv.Error, ValueError) as exc:
        raise HTTPException(status_code=422, detail=f"CSV okunamadi: {exc}") from None
    count = s.csv_islemlerini_ice_aktar(rows)
    return {"aktarilanIslemSayisi": count}


@router.get("", response_model=list[IslemCiktisi])
def listele(response: Response, baslangic: date | None = None, bitis: date | None = None,
            hesap_id: int | None = Query(default=None, alias="hesapId"),
            kategori_id: int | None = Query(default=None, alias="kategoriId"),
            tur: str | None = Query(default=None, pattern="^(gelir|gider)$"),
            sayfa: int = Query(default=1, ge=1), boyut: int = Query(default=20, ge=1, le=100),
            s: ButceServisi = Depends(butce_servisi)):
    rows, total = s.islemler(baslangic=baslangic.isoformat() if baslangic else None,
                             bitis=bitis.isoformat() if bitis else None, hesap_id=hesap_id,
                             kategori_id=kategori_id, tur=tur, sayfa=sayfa, boyut=boyut)
    response.headers["X-Toplam-Kayit"] = str(total)
    return rows


@router.post("", response_model=IslemCiktisi, status_code=status.HTTP_201_CREATED)
def ekle(data: IslemGirdisi, s: ButceServisi = Depends(butce_servisi)):
    return s.islem_ekle(data)


@router.get("/{islem_id}", response_model=IslemCiktisi)
def getir(islem_id: int, s: ButceServisi = Depends(butce_servisi)):
    return s.islem_getir(islem_id)


@router.put("/{islem_id}", response_model=IslemCiktisi)
def guncelle(islem_id: int, data: IslemGirdisi, s: ButceServisi = Depends(butce_servisi)):
    return s.islem_guncelle(islem_id, data)


@router.delete("/{islem_id}", status_code=status.HTTP_204_NO_CONTENT)
def sil(islem_id: int, s: ButceServisi = Depends(butce_servisi)):
    s.islem_sil(islem_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
