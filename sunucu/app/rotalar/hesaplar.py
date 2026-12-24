"""Kullanıcının nakit, banka ve kredi hesapları."""

from fastapi import APIRouter, Depends

from app.bagimliliklar import butce_servisi
from app.modeller import HesapCiktisi, HesapGirdisi
from app.servis import ButceServisi

router = APIRouter(prefix="/hesaplar", tags=["Hesaplar"])


@router.get("", response_model=list[HesapCiktisi])
def hesap_liste(servis: ButceServisi = Depends(butce_servisi)):
    return servis.hesaplar()


@router.post("", response_model=HesapCiktisi, status_code=201)
def hesap_olustur(veri: HesapGirdisi, servis: ButceServisi = Depends(butce_servisi)):
    return servis.hesap_ekle(veri)


@router.put("/{hesap_id}", response_model=HesapCiktisi)
def hesap_guncelle(
    hesap_id: int, veri: HesapGirdisi, servis: ButceServisi = Depends(butce_servisi)
):
    return servis.hesap_guncelle(hesap_id, veri)


@router.delete("/{hesap_id}", status_code=204)
def hesap_sil(hesap_id: int, servis: ButceServisi = Depends(butce_servisi)) -> None:
    servis.hesap_sil(hesap_id)
