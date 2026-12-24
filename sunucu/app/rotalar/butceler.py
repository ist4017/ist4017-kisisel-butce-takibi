"""Kategori başına aylık bütçe sınırları."""

from fastapi import APIRouter, Depends

from app.bagimliliklar import butce_servisi
from app.modeller import ButceCiktisi, ButceGirdisi
from app.servis import ButceServisi

router = APIRouter(prefix="/butceler", tags=["Bütçeler"])


@router.get("", response_model=list[ButceCiktisi])
def butce_liste(ay: str, servis: ButceServisi = Depends(butce_servisi)):
    return servis.butceler(ay)


@router.post("", response_model=ButceCiktisi, status_code=201)
def butce_olustur(veri: ButceGirdisi, servis: ButceServisi = Depends(butce_servisi)):
    return servis.butce_ekle(veri)
