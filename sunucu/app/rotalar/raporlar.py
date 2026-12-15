"""Aylik gelir, gider ve butce ilerleme raporlari."""
from fastapi import APIRouter, Depends, Query
from app.bagimliliklar import butce_servisi
from app.modeller import AylikRapor
from app.servis import ButceServisi

router = APIRouter(prefix="/raporlar", tags=["Raporlar"])


@router.get("/aylik", response_model=AylikRapor)
def aylik(ay: str = Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
          s: ButceServisi = Depends(butce_servisi)):
    return s.aylik_rapor(ay)
