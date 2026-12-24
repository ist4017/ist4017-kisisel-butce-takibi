"""Her ay tekrarlayan gider planları (kira, abonelik gibi)."""

from datetime import date

from fastapi import APIRouter, Depends

from app.bagimliliklar import butce_servisi
from app.modeller import YinelenenIslemCiktisi, YinelenenIslemGirdisi
from app.servis import ButceServisi

router = APIRouter(prefix="/yinelenen", tags=["Yinelenen İşlemler"])


@router.get("", response_model=list[YinelenenIslemCiktisi])
def yinelenen_liste(servis: ButceServisi = Depends(butce_servisi)):
    return servis.yinelenen_islemler()


@router.post("", response_model=YinelenenIslemCiktisi, status_code=201)
def yinelenen_olustur(
    veri: YinelenenIslemGirdisi, servis: ButceServisi = Depends(butce_servisi)
):
    return servis.yinelenen_islem_ekle(veri)


@router.post("/uret")
def yinelenen_uret(ay: str | None = None, servis: ButceServisi = Depends(butce_servisi)):
    """Planların o aya ait işlemlerini oluşturur; ay verilmezse bu ay kullanılır."""
    hedef_ay = ay or date.today().strftime("%Y-%m")
    return {"ay": hedef_ay, "olusturulanIslemSayisi": servis.yinelenenleri_uret(hedef_ay)}


@router.delete("/{yinelenen_id}", status_code=204)
def yinelenen_durdur(yinelenen_id: int, servis: ButceServisi = Depends(butce_servisi)) -> None:
    """Planı silmez, durdurur; geçmişte oluşturduğu işlemler korunur."""
    servis.yinelenen_islem_durdur(yinelenen_id)
