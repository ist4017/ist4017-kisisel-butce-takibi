"""Yönetici rotaları: anonim sayılar ve varsayılan kategoriler."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.bagimliliklar import yonetici_gerekli
from app.modeller import KategoriCiktisi, KategoriGirdisi, YonetimOzeti
from app.orm_modeller import ButceDB, HesapDB, IslemDB, KategoriDB, KullaniciDB, YinelenenIslemDB
from app.veritabani import get_db

# Yönetici denetimi router düzeyindedir; buradaki hiçbir rota onu unutamaz.
router = APIRouter(
    prefix="/yonetim", tags=["Yönetim"], dependencies=[Depends(yonetici_gerekli)]
)


def ayni_kategori_yoksa_devam(db: Session, veri: KategoriGirdisi, haric_id: int | None = None) -> None:
    """Aynı ad ve türde başka bir varsayılan kategori varsa 409 fırlatır.

    UNIQUE kısıtı burada yetmez: SQL'de NULL değerler birbirine eşit sayılmaz,
    varsayılan kategorilerin kullanici_id alanı ise NULL'dır.
    """
    mevcut = db.scalar(
        select(KategoriDB).where(
            KategoriDB.kullanici_id.is_(None),
            KategoriDB.ad == veri.ad,
            KategoriDB.tur == veri.tur,
        )
    )
    if mevcut is not None and mevcut.id != haric_id:
        raise HTTPException(status_code=409, detail="Bu varsayılan kategori zaten var")


@router.get("/ozet", response_model=YonetimOzeti)
def yonetim_ozeti(db: Session = Depends(get_db)):
    """Yalnız kayıt sayılarını döner; kişi ve işlem bilgisi içermez."""
    return {
        "kullanici_sayisi": db.scalar(select(func.count()).select_from(KullaniciDB)),
        "hesap_sayisi": db.scalar(select(func.count()).select_from(HesapDB)),
        "islem_sayisi": db.scalar(select(func.count()).select_from(IslemDB)),
    }


@router.get("/kategoriler", response_model=list[KategoriCiktisi])
def varsayilan_kategori_liste(db: Session = Depends(get_db)):
    stmt = (
        select(KategoriDB)
        .where(KategoriDB.kullanici_id.is_(None))
        .order_by(KategoriDB.tur, KategoriDB.ad)
    )
    return db.execute(stmt).scalars().all()


@router.post("/kategoriler", response_model=KategoriCiktisi, status_code=201)
def varsayilan_kategori_olustur(veri: KategoriGirdisi, db: Session = Depends(get_db)):
    ayni_kategori_yoksa_devam(db, veri)
    kategori = KategoriDB(kullanici_id=None, **veri.model_dump())
    db.add(kategori)
    db.commit()
    return kategori


@router.put("/kategoriler/{kategori_id}", response_model=KategoriCiktisi)
def varsayilan_kategori_guncelle(
    kategori_id: int, veri: KategoriGirdisi, db: Session = Depends(get_db)
):
    kategori = db.get(KategoriDB, kategori_id)
    if kategori is None or not kategori.varsayilan:
        raise HTTPException(status_code=404, detail="Varsayılan kategori bulunamadı")
    ayni_kategori_yoksa_devam(db, veri, haric_id=kategori_id)
    if kategori.tur != veri.tur:
        # Tür değişirse geçmiş giderler gelire dönüşür ve eski raporlar bozulur.
        for model in (IslemDB, ButceDB, YinelenenIslemDB):
            if db.scalar(select(model.id).where(model.kategori_id == kategori_id).limit(1)):
                raise HTTPException(
                    status_code=409, detail="Kullanılmış bir kategorinin türü değiştirilemez"
                )
    kategori.ad = veri.ad
    kategori.tur = veri.tur
    db.commit()
    return kategori
