"""Kullanici kimligine bagli veri erisim katmani.

Her sorgu ve mutasyon servis kullanicisina sinirlanir. Sahibi olmayan
kayitlar 404 doner; boylece sistem kaydin varligini aciklamaz.
"""
import calendar
from datetime import date

from fastapi import HTTPException
from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modeller import (ButceGirdisi, HesapGirdisi, IslemGirdisi, KategoriGirdisi,
                          YinelenenIslemGirdisi)
from app.orm_modeller import ButceDB, HesapDB, IslemDB, KategoriDB, YinelenenIslemDB


def ay_dogrula(ay: str) -> None:
    try:
        if len(ay) != 7 or ay[4] != "-":
            raise ValueError
        date.fromisoformat(ay + "-01")
    except ValueError:
        raise HTTPException(status_code=422, detail="Ay bicimi YYYY-AA olmali") from None


def ay_araligi(ay: str) -> tuple[str, str]:
    ay_dogrula(ay)
    baslangic = date.fromisoformat(ay + "-01")
    sonraki_ay = date(baslangic.year + (baslangic.month == 12), baslangic.month % 12 + 1, 1)
    return baslangic.isoformat(), sonraki_ay.isoformat()


class ButceServisi:
    def __init__(self, db: Session, kullanici_id: int):
        self.db = db
        self.kullanici_id = kullanici_id

    def _hesap(self, hesap_id: int) -> HesapDB:
        item = self.db.scalar(select(HesapDB).where(
            HesapDB.id == hesap_id, HesapDB.kullanici_id == self.kullanici_id))
        if item is None:
            raise HTTPException(status_code=404, detail="Hesap bulunamadi")
        return item

    def _kategori(self, kategori_id: int, tur: str | None = None) -> KategoriDB:
        item = self.db.scalar(select(KategoriDB).where(
            KategoriDB.id == kategori_id,
            or_(KategoriDB.kullanici_id == self.kullanici_id, KategoriDB.kullanici_id.is_(None))))
        if item is None:
            raise HTTPException(status_code=404, detail="Kategori bulunamadi")
        if tur is not None and item.tur != tur:
            raise HTTPException(status_code=422, detail="Kategori turu islemle uyusmuyor")
        return item

    def _islem(self, islem_id: int) -> IslemDB:
        item = self.db.scalar(select(IslemDB).where(
            IslemDB.id == islem_id, IslemDB.kullanici_id == self.kullanici_id))
        if item is None:
            raise HTTPException(status_code=404, detail="Islem bulunamadi")
        return item

    @staticmethod
    def _account_dict(item: HesapDB) -> dict:
        return {"id": item.id, "ad": item.ad, "tur": item.tur, "acilis_kurus": item.acilis_kurus}

    def hesaplar(self) -> list[dict]:
        net = case((KategoriDB.tur == "gelir", IslemDB.tutar_kurus),
                   else_=-IslemDB.tutar_kurus)
        rows = self.db.execute(select(HesapDB, func.coalesce(func.sum(net), 0))
            .outerjoin(IslemDB, IslemDB.hesap_id == HesapDB.id)
            .outerjoin(KategoriDB, KategoriDB.id == IslemDB.kategori_id)
            .where(HesapDB.kullanici_id == self.kullanici_id)
            .group_by(HesapDB.id).order_by(HesapDB.id)).all()
        return [{**self._account_dict(account),
                 "bakiye_kurus": account.acilis_kurus + int(net_kurus)}
                for account, net_kurus in rows]

    def hesap_ekle(self, data: HesapGirdisi) -> dict:
        item = HesapDB(kullanici_id=self.kullanici_id, **data.model_dump())
        self.db.add(item); self.db.commit(); self.db.refresh(item)
        return {**self._account_dict(item), "bakiye_kurus": item.acilis_kurus}

    def hesap_guncelle(self, hesap_id: int, data: HesapGirdisi) -> dict:
        item = self._hesap(hesap_id)
        item.ad, item.tur, item.acilis_kurus = data.ad, data.tur, data.acilis_kurus
        self.db.commit()
        return next(row for row in self.hesaplar() if row["id"] == item.id)

    def hesap_sil(self, hesap_id: int) -> None:
        item = self._hesap(hesap_id)
        self.db.delete(item); self.db.commit()

    def kategoriler(self) -> list[dict]:
        rows = self.db.scalars(select(KategoriDB).where(
            or_(KategoriDB.kullanici_id.is_(None), KategoriDB.kullanici_id == self.kullanici_id))
            .order_by(KategoriDB.tur, KategoriDB.ad)).all()
        return [{"id": c.id, "kullanici_id": c.kullanici_id, "ad": c.ad,
                 "tur": c.tur, "varsayilan": c.kullanici_id is None} for c in rows]

    def kategori_ekle(self, data: KategoriGirdisi) -> dict:
        exists = self.db.scalar(select(KategoriDB.id).where(
            KategoriDB.kullanici_id == self.kullanici_id, KategoriDB.ad == data.ad, KategoriDB.tur == data.tur))
        if exists:
            raise HTTPException(status_code=409, detail="Bu kategori zaten var")
        item = KategoriDB(kullanici_id=self.kullanici_id, **data.model_dump())
        self.db.add(item)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Bu kategori zaten var") from None
        self.db.refresh(item)
        return {"id": item.id, "kullanici_id": item.kullanici_id, "ad": item.ad,
                "tur": item.tur, "varsayilan": False}

    def _islem_dict(self, item: IslemDB) -> dict:
        category = self.db.get(KategoriDB, item.kategori_id)
        account = self._hesap(item.hesap_id)
        return {"id": item.id, "hesap_id": item.hesap_id, "kategori_id": item.kategori_id,
                "kategori_adi": category.ad, "tur": category.tur, "tutar_kurus": item.tutar_kurus,
                "tarih": item.tarih, "aciklama": item.aciklama, "hesap_adi": account.ad}

    def islem_getir(self, islem_id: int) -> dict:
        return self._islem_dict(self._islem(islem_id))

    def islemler(self, *, baslangic=None, bitis=None, hesap_id=None, kategori_id=None,
                 tur=None, sayfa=1, boyut=20) -> tuple[list[dict], int]:
        # Filtrede tahmin edilen yabanci kimlik de 404 ile gizlenir.
        if hesap_id is not None:
            self._hesap(hesap_id)
        if kategori_id is not None:
            self._kategori(kategori_id)
        filters = [IslemDB.kullanici_id == self.kullanici_id]
        if baslangic:
            filters.append(IslemDB.tarih >= baslangic)
        if bitis:
            filters.append(IslemDB.tarih <= bitis)
        if hesap_id is not None:
            filters.append(IslemDB.hesap_id == hesap_id)
        if kategori_id is not None:
            filters.append(IslemDB.kategori_id == kategori_id)
        if tur:
            filters.append(KategoriDB.tur == tur)
        stmt = select(IslemDB).join(KategoriDB, KategoriDB.id == IslemDB.kategori_id).where(
            *filters).order_by(IslemDB.tarih.desc(), IslemDB.id.desc())
        count_stmt = select(func.count()).select_from(IslemDB).join(
            KategoriDB, KategoriDB.id == IslemDB.kategori_id).where(*filters)
        total = self.db.scalar(count_stmt) or 0
        rows = self.db.scalars(stmt.offset((sayfa - 1) * boyut).limit(boyut)).all()
        return [self._islem_dict(row) for row in rows], total

    def csv_islemleri(self) -> list[dict]:
        rows = self.db.execute(select(IslemDB, KategoriDB.ad, KategoriDB.tur, HesapDB.ad)
            .join(KategoriDB, KategoriDB.id == IslemDB.kategori_id)
            .join(HesapDB, HesapDB.id == IslemDB.hesap_id)
            .where(IslemDB.kullanici_id == self.kullanici_id)
            .order_by(IslemDB.tarih, IslemDB.id)).all()
        return [{"tarih": item.tarih, "tur": category_type, "hesap": account_name,
                 "kategori": category_name, "tutar_kurus": item.tutar_kurus,
                 "aciklama": item.aciklama}
                for item, category_name, category_type, account_name in rows]

    def csv_islemlerini_ice_aktar(self, rows: list[dict]) -> int:
        from datetime import date as date_type
        from app.modeller import IslemGirdisi

        if len(rows) > 5000:
            raise HTTPException(status_code=413, detail="Bir seferde en fazla 5000 islem aktarilabilir")
        prepared = []
        errors = []
        required = {"tarih", "tur", "hesap", "kategori", "tutar_kurus", "aciklama"}

        def unescape_spreadsheet_text(value: str) -> str:
            dangerous = ("=", "+", "-", "@")
            if value.startswith("''") and value[2:].lstrip(" \t\r\n").startswith(dangerous):
                return value[1:]
            if value.startswith("'") and value[1:].lstrip(" \t\r\n").startswith(dangerous):
                return value[1:]
            return value

        for line_no, row in enumerate(rows, start=2):
            if not required.issubset(row) or any(row.get(key) is None for key in required):
                errors.append(f"Satir {line_no}: CSV sutunlari eksik")
                continue
            try:
                date_type.fromisoformat(str(row["tarih"]).strip())
                kind = str(row["tur"]).strip()
                amount = int(str(row["tutar_kurus"]).strip())
                if kind not in {"gelir", "gider"}:
                    raise ValueError("Tur gelir veya gider olmali")
                account_name = unescape_spreadsheet_text(str(row["hesap"]).strip())
                account_ids = self.db.scalars(select(HesapDB.id).where(
                    HesapDB.kullanici_id == self.kullanici_id,
                    HesapDB.ad == account_name)).all()
                if len(account_ids) != 1:
                    raise ValueError("Hesap adi bulunamadi veya tekil degil")
                category_ids = self.db.scalars(select(KategoriDB.id).where(
                    KategoriDB.ad == unescape_spreadsheet_text(str(row["kategori"]).strip()), KategoriDB.tur == kind,
                    or_(KategoriDB.kullanici_id == self.kullanici_id,
                        KategoriDB.kullanici_id.is_(None)))).all()
                if len(category_ids) != 1:
                    raise ValueError("Kategori adi bulunamadi veya tekil degil")
                payload = IslemGirdisi(hesap_id=account_ids[0], kategori_id=category_ids[0],
                    tutar_kurus=amount, tarih=str(row["tarih"]).strip(),
                    aciklama=unescape_spreadsheet_text(str(row.get("aciklama", "")).strip()))
                prepared.append(IslemDB(kullanici_id=self.kullanici_id, **payload.model_dump()))
            except (ValueError, TypeError) as exc:
                errors.append(f"Satir {line_no}: {exc}")
        if errors:
            raise HTTPException(status_code=422, detail=errors[:20])
        self.db.add_all(prepared)
        self.db.commit()
        return len(prepared)

    def islem_ekle(self, data: IslemGirdisi) -> dict:
        self._hesap(data.hesap_id)
        self._kategori(data.kategori_id)
        item = IslemDB(kullanici_id=self.kullanici_id, **data.model_dump())
        self.db.add(item); self.db.commit(); self.db.refresh(item)
        return self._islem_dict(item)

    def islem_guncelle(self, islem_id: int, data: IslemGirdisi) -> dict:
        item = self._islem(islem_id)
        self._hesap(data.hesap_id)
        self._kategori(data.kategori_id)
        for name, value in data.model_dump().items():
            setattr(item, name, value)
        self.db.commit()
        return self._islem_dict(item)

    def islem_sil(self, islem_id: int) -> None:
        item = self._islem(islem_id)
        self.db.delete(item); self.db.commit()

    def butceler(self, ay: str) -> list[dict]:
        start, end = ay_araligi(ay)
        spent = (select(IslemDB.kategori_id.label("kategori_id"),
                        func.sum(IslemDB.tutar_kurus).label("toplam"))
            .join(KategoriDB, KategoriDB.id == IslemDB.kategori_id)
            .where(IslemDB.kullanici_id == self.kullanici_id, KategoriDB.tur == "gider",
                   IslemDB.tarih >= start, IslemDB.tarih < end)
            .group_by(IslemDB.kategori_id).subquery())
        rows = self.db.execute(select(ButceDB, KategoriDB.ad,
                func.coalesce(spent.c.toplam, 0))
            .join(KategoriDB, KategoriDB.id == ButceDB.kategori_id)
            .outerjoin(spent, spent.c.kategori_id == ButceDB.kategori_id)
            .where(ButceDB.kullanici_id == self.kullanici_id, ButceDB.ay == ay)).all()
        return [{"id": budget.id, "kategori_id": budget.kategori_id, "kategori_adi": name,
                 "ay": budget.ay, "sinir_kurus": budget.sinir_kurus,
                 "harcanan_kurus": int(total), "yuzde": int(total) * 100 // budget.sinir_kurus}
                for budget, name, total in rows]

    def butce_ekle(self, data: ButceGirdisi) -> dict:
        ay_dogrula(data.ay)
        self._kategori(data.kategori_id, "gider")
        exists = self.db.scalar(select(ButceDB.id).where(
            ButceDB.kullanici_id == self.kullanici_id,
            ButceDB.kategori_id == data.kategori_id, ButceDB.ay == data.ay))
        if exists:
            raise HTTPException(status_code=409, detail="Bu kategori ve ay icin butce zaten var")
        item = ButceDB(kullanici_id=self.kullanici_id, **data.model_dump())
        self.db.add(item)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Bu kategori ve ay icin butce zaten var") from None
        return next(row for row in self.butceler(data.ay) if row["kategori_id"] == data.kategori_id)

    def aylik_rapor(self, ay: str) -> dict:
        start, end = ay_araligi(ay)
        totals = (select(IslemDB.kategori_id.label("kategori_id"),
                func.sum(case((KategoriDB.tur == "gelir", IslemDB.tutar_kurus), else_=0)).label("gelir"),
                func.sum(case((KategoriDB.tur == "gider", IslemDB.tutar_kurus), else_=0)).label("gider"))
            .join(KategoriDB, KategoriDB.id == IslemDB.kategori_id)
            .where(IslemDB.kullanici_id == self.kullanici_id,
                   IslemDB.tarih >= start, IslemDB.tarih < end)
            .group_by(IslemDB.kategori_id).subquery())
        rows = self.db.execute(select(KategoriDB.id, KategoriDB.ad, KategoriDB.tur,
                func.coalesce(totals.c.gelir, 0), func.coalesce(totals.c.gider, 0), ButceDB.sinir_kurus)
            .outerjoin(totals, totals.c.kategori_id == KategoriDB.id)
            .outerjoin(ButceDB, and_(ButceDB.kategori_id == KategoriDB.id,
                                     ButceDB.kullanici_id == self.kullanici_id, ButceDB.ay == ay))
            .where(or_(KategoriDB.kullanici_id.is_(None), KategoriDB.kullanici_id == self.kullanici_id),
                       or_(totals.c.kategori_id.is_not(None), ButceDB.id.is_not(None)))
            .order_by(KategoriDB.ad)).all()
        income = expense = 0
        details = []
        for category_id, name, kind, income_total, expense_total, limit in rows:
            income += int(income_total)
            expense += int(expense_total)
            if kind == "gider":
                spent = int(expense_total)
                details.append({"kategori_id": category_id, "kategori_adi": name,
                    "harcanan_kurus": spent, "butce_kurus": limit,
                    "yuzde": spent * 100 // limit if limit else 0})
        return {"ay": ay, "toplam_gelir_kurus": income, "toplam_gider_kurus": expense,
                "net_kurus": income - expense, "kategoriler": details}

    def yinelenen_islemler(self) -> list[dict]:
        rows = self.db.execute(select(YinelenenIslemDB, HesapDB.ad, KategoriDB.ad)
            .join(HesapDB, HesapDB.id == YinelenenIslemDB.hesap_id)
            .join(KategoriDB, KategoriDB.id == YinelenenIslemDB.kategori_id)
            .where(YinelenenIslemDB.kullanici_id == self.kullanici_id)
            .order_by(YinelenenIslemDB.id)).all()
        return [{"id": item.id, "hesap_id": item.hesap_id, "kategori_id": item.kategori_id,
                 "kategori_adi": category_name, "hesap_adi": account_name,
                 "tutar_kurus": item.tutar_kurus, "aciklama": item.aciklama,
                 "gun": item.gun, "baslangic_ayi": item.baslangic_ayi, "aktif": item.aktif}
                for item, account_name, category_name in rows]

    def yinelenen_islem_ekle(self, data: YinelenenIslemGirdisi) -> dict:
        self._hesap(data.hesap_id)
        self._kategori(data.kategori_id, "gider")
        item = YinelenenIslemDB(kullanici_id=self.kullanici_id, **data.model_dump())
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return next(row for row in self.yinelenen_islemler() if row["id"] == item.id)

    def yinelenenleri_uret(self, ay: str) -> int:
        ay_dogrula(ay)
        # Worker ve API aynı ayı eşzamanlı üretirse UNIQUE kısıtı çakışmayı
        # IntegrityError ile bildirir. Bir kez daha denenir: ikinci denemede
        # kayıtlar zaten var olduğu için sayım doğru çıkar.
        for _ in range(2):
            try:
                return self._yinelenenleri_uret_dene(ay)
            except IntegrityError:
                self.db.rollback()
        return 0

    def _yinelenenleri_uret_dene(self, ay: str) -> int:
        items = self.db.scalars(select(YinelenenIslemDB).where(
            YinelenenIslemDB.kullanici_id == self.kullanici_id,
            YinelenenIslemDB.aktif.is_(True), YinelenenIslemDB.baslangic_ayi <= ay)).all()
        created = 0
        year, month = map(int, ay.split("-"))
        for item in items:
            exists = self.db.scalar(select(IslemDB.id).where(
                IslemDB.yinelenen_id == item.id, IslemDB.yinelenen_ay == ay))
            if exists:
                continue
            day = min(item.gun, calendar.monthrange(year, month)[1])
            self.db.add(IslemDB(kullanici_id=self.kullanici_id, hesap_id=item.hesap_id,
                kategori_id=item.kategori_id, tutar_kurus=item.tutar_kurus,
                tarih=date(year, month, day).isoformat(), aciklama=item.aciklama,
                yinelenen_id=item.id, yinelenen_ay=ay))
            created += 1
        if created:
            self.db.commit()
        return created

    def yinelenen_islem_durdur(self, islem_id: int) -> None:
        item = self.db.scalar(select(YinelenenIslemDB).where(
            YinelenenIslemDB.id == islem_id,
            YinelenenIslemDB.kullanici_id == self.kullanici_id))
        if item is None:
            raise HTTPException(status_code=404, detail="Yinelenen islem bulunamadi")
        item.aktif = False
        self.db.commit()
