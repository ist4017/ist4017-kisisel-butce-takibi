"""Yonetici: anonim sayimlar ve paylasilan kategori sozlugu."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.bagimliliklar import yonetici_gerekli
from app.modeller import KategoriCiktisi, KategoriGirdisi, YonetimOzeti
from app.orm_modeller import (ButceDB, HesapDB, IslemDB, KategoriDB,
                              KullaniciDB, YinelenenIslemDB)
from app.veritabani import get_db

router = APIRouter(prefix="/yonetim", tags=["Yonetim"])


@router.get("/ozet", response_model=YonetimOzeti)
def ozet(_admin: KullaniciDB = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    # Yonetim paneli yalnizca anonim adetleri gosterir; kisi ve islem satiri donmez.
    return {"kullanici_sayisi": db.scalar(select(func.count()).select_from(KullaniciDB)) or 0,
            "hesap_sayisi": db.scalar(select(func.count()).select_from(HesapDB)) or 0,
            "islem_sayisi": db.scalar(select(func.count()).select_from(IslemDB)) or 0}


@router.get("/kategoriler", response_model=list[KategoriCiktisi])
def kategoriler(_admin: KullaniciDB = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    rows = db.scalars(select(KategoriDB).where(KategoriDB.kullanici_id.is_(None))
                      .order_by(KategoriDB.tur, KategoriDB.ad)).all()
    return [{"id": row.id, "kullanici_id": None, "ad": row.ad, "tur": row.tur, "varsayilan": True}
            for row in rows]


@router.post("/kategoriler", response_model=KategoriCiktisi, status_code=status.HTTP_201_CREATED)
def kategori_ekle(data: KategoriGirdisi, _admin: KullaniciDB = Depends(yonetici_gerekli),
                  db: Session = Depends(get_db)):
    exists = db.scalar(select(KategoriDB.id).where(KategoriDB.kullanici_id.is_(None),
        KategoriDB.ad == data.ad, KategoriDB.tur == data.tur))
    if exists:
        raise HTTPException(status_code=409, detail="Varsayilan kategori zaten var")
    item = KategoriDB(kullanici_id=None, **data.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return {"id": item.id, "kullanici_id": None, "ad": item.ad, "tur": item.tur, "varsayilan": True}


@router.put("/kategoriler/{kategori_id}", response_model=KategoriCiktisi)
def kategori_guncelle(kategori_id: int, data: KategoriGirdisi,
                      _admin: KullaniciDB = Depends(yonetici_gerekli), db: Session = Depends(get_db)):
    item = db.scalar(select(KategoriDB).where(KategoriDB.id == kategori_id,
                                               KategoriDB.kullanici_id.is_(None)))
    if item is None:
        raise HTTPException(status_code=404, detail="Varsayilan kategori bulunamadi")
    if item.tur != data.tur:
        used = any(db.scalar(select(model.id).where(model.kategori_id == kategori_id).limit(1))
                   for model in (IslemDB, ButceDB, YinelenenIslemDB))
        if used:
            raise HTTPException(status_code=409,
                detail="Kullanilmis kategorinin turu degistirilemez; gecmis raporlar etkilenir")
    item.ad, item.tur = data.ad, data.tur
    db.commit()
    return {"id": item.id, "kullanici_id": None, "ad": item.ad, "tur": item.tur, "varsayilan": True}
