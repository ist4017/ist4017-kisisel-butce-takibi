"""Aylik kategori bazli butce limitleri."""
from fastapi import APIRouter, Depends, Query, status
from app.bagimliliklar import butce_servisi
from app.modeller import ButceCiktisi, ButceGirdisi
from app.servis import ButceServisi

router = APIRouter(prefix="/butceler", tags=["Butceler"])


@router.get("", response_model=list[ButceCiktisi])
def listele(ay: str = Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
            s: ButceServisi = Depends(butce_servisi)):
    return s.butceler(ay)


@router.post("", response_model=ButceCiktisi, status_code=status.HTTP_201_CREATED)
def ekle(data: ButceGirdisi, s: ButceServisi = Depends(butce_servisi)):
    return s.butce_ekle(data)
