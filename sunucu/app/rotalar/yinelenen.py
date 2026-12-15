"""Aylik tekrar eden gider sablonlari."""
from datetime import date

from fastapi import APIRouter, Depends, Query, Response, status

from app.bagimliliklar import butce_servisi
from app.modeller import YinelenenIslemCiktisi, YinelenenIslemGirdisi
from app.servis import ButceServisi

router = APIRouter(prefix="/yinelenen", tags=["Yinelenen Islemler"])


@router.get("", response_model=list[YinelenenIslemCiktisi])
def listele(s: ButceServisi = Depends(butce_servisi)):
    return s.yinelenen_islemler()


@router.post("", response_model=YinelenenIslemCiktisi, status_code=status.HTTP_201_CREATED)
def ekle(data: YinelenenIslemGirdisi, s: ButceServisi = Depends(butce_servisi)):
    return s.yinelenen_islem_ekle(data)


@router.post("/uret", status_code=status.HTTP_200_OK)
def uret(ay: str | None = Query(default=None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
         s: ButceServisi = Depends(butce_servisi)):
    hedef_ay = ay or date.today().strftime("%Y-%m")
    return {"ay": hedef_ay, "olusturulanIslemSayisi": s.yinelenenleri_uret(hedef_ay)}


@router.delete("/{yinelenen_id}", status_code=status.HTTP_204_NO_CONTENT)
def durdur(yinelenen_id: int, s: ButceServisi = Depends(butce_servisi)):
    s.yinelenen_islem_durdur(yinelenen_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
