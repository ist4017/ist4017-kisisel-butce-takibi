"""Varsayılan ve kullanıcıya özel gelir/gider kategorileri."""

from fastapi import APIRouter, Depends

from app.bagimliliklar import butce_servisi
from app.modeller import KategoriCiktisi, KategoriGirdisi
from app.servis import ButceServisi

router = APIRouter(prefix="/kategoriler", tags=["Kategoriler"])


@router.get("", response_model=list[KategoriCiktisi])
def kategori_liste(servis: ButceServisi = Depends(butce_servisi)):
    return servis.kategoriler()


@router.post("", response_model=KategoriCiktisi, status_code=201)
def kategori_olustur(veri: KategoriGirdisi, servis: ButceServisi = Depends(butce_servisi)):
    return servis.kategori_ekle(veri)
