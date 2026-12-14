"""Kullaniciya ait banka, nakit ve kredi hesaplari."""
from fastapi import APIRouter, Depends, Response, status
from app.bagimliliklar import butce_servisi
from app.modeller import HesapCiktisi, HesapGirdisi
from app.servis import ButceServisi

router = APIRouter(prefix="/hesaplar", tags=["Hesaplar"])


@router.get("", response_model=list[HesapCiktisi])
def listele(s: ButceServisi = Depends(butce_servisi)):
    return s.hesaplar()


@router.post("", response_model=HesapCiktisi, status_code=status.HTTP_201_CREATED)
def ekle(data: HesapGirdisi, s: ButceServisi = Depends(butce_servisi)):
    return s.hesap_ekle(data)


@router.put("/{hesap_id}", response_model=HesapCiktisi)
def guncelle(hesap_id: int, data: HesapGirdisi, s: ButceServisi = Depends(butce_servisi)):
    return s.hesap_guncelle(hesap_id, data)


@router.delete("/{hesap_id}", status_code=status.HTTP_204_NO_CONTENT)
def sil(hesap_id: int, s: ButceServisi = Depends(butce_servisi)):
    s.hesap_sil(hesap_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
