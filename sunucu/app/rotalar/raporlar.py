"""Aylık gelir, gider ve bütçe doluluğu raporu."""

from fastapi import APIRouter, Depends

from app.bagimliliklar import butce_servisi
from app.modeller import AylikRapor
from app.servis import ButceServisi

router = APIRouter(prefix="/raporlar", tags=["Raporlar"])


@router.get("/aylik", response_model=AylikRapor)
def aylik_rapor(ay: str, servis: ButceServisi = Depends(butce_servisi)):
    return servis.aylik_rapor(ay)
