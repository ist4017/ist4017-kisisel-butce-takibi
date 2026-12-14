"""Varsayilan ve kullaniciya ozel gelir/gider kategorileri."""
from fastapi import APIRouter, Depends, status
from app.bagimliliklar import butce_servisi
from app.modeller import KategoriCiktisi, KategoriGirdisi
from app.servis import ButceServisi

router = APIRouter(prefix="/kategoriler", tags=["Kategoriler"])


@router.get("", response_model=list[KategoriCiktisi])
def listele(s: ButceServisi = Depends(butce_servisi)):
    return s.kategoriler()


@router.post("", response_model=KategoriCiktisi, status_code=status.HTTP_201_CREATED)
def ekle(data: KategoriGirdisi, s: ButceServisi = Depends(butce_servisi)):
    return s.kategori_ekle(data)
