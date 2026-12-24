"""Kullanıcının kimliğine bağlı veri katmanı.

Her sorgu isteği yapan kullanıcıya süzülür. Başkasının kaydı 404 döner;
böylece o kaydın var olduğu bilgisi bile sızmaz.
"""

import calendar
from datetime import date

from fastapi import HTTPException
from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modeller import (
    ButceGirdisi,
    HesapGirdisi,
    IslemGirdisi,
    KategoriGirdisi,
    YinelenenIslemGirdisi,
)
from app.orm_modeller import ButceDB, HesapDB, IslemDB, KategoriDB, YinelenenIslemDB

CSV_SUTUNLARI = ["tarih", "tur", "hesap", "kategori", "tutar_kurus", "aciklama"]
CSV_SATIR_SINIRI = 5000


def ay_dogrula(ay: str) -> None:
    """Ay "2026-11" biçiminde değilse 422 fırlatır."""
    try:
        if len(ay) != 7 or ay[4] != "-":
            raise ValueError
        date.fromisoformat(f"{ay}-01")
    except ValueError:
        raise HTTPException(status_code=422, detail="Ay biçimi YYYY-AA olmalı") from None


def yuzde_hesapla(harcanan_kurus: int, sinir_kurus: int | None) -> int:
    return harcanan_kurus * 100 // sinir_kurus if sinir_kurus else 0


def formul_korumasi_ekle(metin: str) -> str:
    """Excel'in formül sanacağı metnin başına ' koyar (CSV enjeksiyonu önlemi)."""
    if metin.lstrip("' \t\r\n").startswith(("=", "+", "-", "@")):
        return "'" + metin
    return metin


def formul_korumasi_kaldir(metin: str) -> str:
    """Dışa aktarırken eklenen ' işaretini içe aktarırken geri alır."""
    if metin.startswith("'") and metin.lstrip("' \t\r\n").startswith(("=", "+", "-", "@")):
        return metin[1:]
    return metin


class ButceServisi:
    def __init__(self, db: Session, kullanici_id: int) -> None:
        self.db = db
        self.kullanici_id = kullanici_id

    # --- Sahiplik denetimi ---

    def _hesap(self, hesap_id: int) -> HesapDB:
        hesap = self.db.get(HesapDB, hesap_id)
        if hesap is None or hesap.kullanici_id != self.kullanici_id:
            raise HTTPException(status_code=404, detail="Hesap bulunamadı")
        return hesap

    def _kategori(self, kategori_id: int) -> KategoriDB:
        """Kategori kullanıcının kendisine ait ya da varsayılan olmalıdır."""
        kategori = self.db.get(KategoriDB, kategori_id)
        if kategori is None or kategori.kullanici_id not in (None, self.kullanici_id):
            raise HTTPException(status_code=404, detail="Kategori bulunamadı")
        return kategori

    def _gider_kategorisi(self, kategori_id: int) -> KategoriDB:
        kategori = self._kategori(kategori_id)
        if kategori.tur != "gider":
            raise HTTPException(status_code=422, detail="Bir gider kategorisi seçilmeli")
        return kategori

    def _islem(self, islem_id: int) -> IslemDB:
        islem = self.db.get(IslemDB, islem_id)
        if islem is None or islem.kullanici_id != self.kullanici_id:
            raise HTTPException(status_code=404, detail="İşlem bulunamadı")
        return islem

    # --- Hesaplar ---

    def _hesap_sozlugu(self, hesap: HesapDB, net_kurus: int) -> dict:
        return {
            "id": hesap.id,
            "ad": hesap.ad,
            "tur": hesap.tur,
            "acilis_kurus": hesap.acilis_kurus,
            "bakiye_kurus": hesap.acilis_kurus + net_kurus,
        }

    def hesaplar(self) -> list[dict]:
        """Bakiye = açılış bakiyesi + gelirler - giderler."""
        net = case(
            (KategoriDB.tur == "gelir", IslemDB.tutar_kurus),
            else_=-IslemDB.tutar_kurus,
        )
        stmt = (
            select(HesapDB, func.coalesce(func.sum(net), 0))
            .outerjoin(IslemDB, IslemDB.hesap_id == HesapDB.id)
            .outerjoin(KategoriDB, KategoriDB.id == IslemDB.kategori_id)
            .where(HesapDB.kullanici_id == self.kullanici_id)
            .group_by(HesapDB.id)
            .order_by(HesapDB.id)
        )
        return [self._hesap_sozlugu(hesap, net_kurus) for hesap, net_kurus in self.db.execute(stmt)]

    def hesap_ekle(self, veri: HesapGirdisi) -> dict:
        hesap = HesapDB(kullanici_id=self.kullanici_id, **veri.model_dump())
        self.db.add(hesap)
        self.db.commit()
        return self._hesap_sozlugu(hesap, 0)

    def hesap_guncelle(self, hesap_id: int, veri: HesapGirdisi) -> dict:
        hesap = self._hesap(hesap_id)
        for alan, deger in veri.model_dump().items():
            setattr(hesap, alan, deger)
        self.db.commit()
        return next(satir for satir in self.hesaplar() if satir["id"] == hesap_id)

    def hesap_sil(self, hesap_id: int) -> None:
        self.db.delete(self._hesap(hesap_id))
        self.db.commit()

    # --- Kategoriler ---

    def kategoriler(self) -> list[KategoriDB]:
        stmt = (
            select(KategoriDB)
            .where(
                or_(
                    KategoriDB.kullanici_id.is_(None),
                    KategoriDB.kullanici_id == self.kullanici_id,
                )
            )
            .order_by(KategoriDB.tur, KategoriDB.ad)
        )
        return list(self.db.execute(stmt).scalars())

    def kategori_ekle(self, veri: KategoriGirdisi) -> KategoriDB:
        kategori = KategoriDB(kullanici_id=self.kullanici_id, **veri.model_dump())
        self.db.add(kategori)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Bu kategori zaten var") from None
        return kategori

    # --- İşlemler ---

    def _islem_sozlugu(self, islem: IslemDB) -> dict:
        return {
            "id": islem.id,
            "hesap_id": islem.hesap_id,
            "hesap_adi": islem.hesap.ad,
            "kategori_id": islem.kategori_id,
            "kategori_adi": islem.kategori.ad,
            "tur": islem.kategori.tur,
            "tutar_kurus": islem.tutar_kurus,
            "tarih": islem.tarih,
            "aciklama": islem.aciklama,
        }

    def islemler(
        self,
        baslangic: str | None = None,
        bitis: str | None = None,
        hesap_id: int | None = None,
        kategori_id: int | None = None,
        tur: str | None = None,
        sayfa: int = 1,
        boyut: int = 20,
    ) -> tuple[list[dict], int]:
        """Süzülmüş işlemlerin bir sayfasını ve toplam kayıt sayısını döner."""
        stmt = select(IslemDB).join(IslemDB.kategori).where(IslemDB.kullanici_id == self.kullanici_id)
        if baslangic is not None:
            stmt = stmt.where(IslemDB.tarih >= baslangic)
        if bitis is not None:
            stmt = stmt.where(IslemDB.tarih <= bitis)
        if hesap_id is not None:
            self._hesap(hesap_id)
            stmt = stmt.where(IslemDB.hesap_id == hesap_id)
        if kategori_id is not None:
            self._kategori(kategori_id)
            stmt = stmt.where(IslemDB.kategori_id == kategori_id)
        if tur is not None:
            stmt = stmt.where(KategoriDB.tur == tur)

        toplam = self.db.scalar(select(func.count()).select_from(stmt.subquery()))
        stmt = (
            stmt.order_by(IslemDB.tarih.desc(), IslemDB.id.desc())
            .offset((sayfa - 1) * boyut)
            .limit(boyut)
        )
        return [self._islem_sozlugu(islem) for islem in self.db.execute(stmt).scalars()], toplam

    def islem_getir(self, islem_id: int) -> dict:
        return self._islem_sozlugu(self._islem(islem_id))

    def islem_ekle(self, veri: IslemGirdisi) -> dict:
        # Yalnız işlemin değil, bağlanacağı hesabın ve kategorinin de sahibi denetlenir.
        self._hesap(veri.hesap_id)
        self._kategori(veri.kategori_id)
        islem = IslemDB(kullanici_id=self.kullanici_id, **veri.model_dump())
        self.db.add(islem)
        self.db.commit()
        return self._islem_sozlugu(islem)

    def islem_guncelle(self, islem_id: int, veri: IslemGirdisi) -> dict:
        islem = self._islem(islem_id)
        self._hesap(veri.hesap_id)
        self._kategori(veri.kategori_id)
        for alan, deger in veri.model_dump().items():
            setattr(islem, alan, deger)
        self.db.commit()
        return self._islem_sozlugu(islem)

    def islem_sil(self, islem_id: int) -> None:
        self.db.delete(self._islem(islem_id))
        self.db.commit()

    # --- CSV aktarımı ---

    def csv_satirlari(self) -> list[dict]:
        stmt = (
            select(IslemDB)
            .where(IslemDB.kullanici_id == self.kullanici_id)
            .order_by(IslemDB.tarih, IslemDB.id)
        )
        return [
            {
                "tarih": islem.tarih,
                "tur": islem.kategori.tur,
                "hesap": formul_korumasi_ekle(islem.hesap.ad),
                "kategori": formul_korumasi_ekle(islem.kategori.ad),
                "tutar_kurus": islem.tutar_kurus,
                "aciklama": formul_korumasi_ekle(islem.aciklama),
            }
            for islem in self.db.execute(stmt).scalars()
        ]

    def _csv_satirini_cevir(self, satir: dict) -> IslemDB:
        """Bir CSV satırını doğrulayıp işleme çevirir; hatalıysa ValueError fırlatır."""
        if any(satir.get(sutun) is None for sutun in CSV_SUTUNLARI):
            raise ValueError("sütun eksik")
        alanlar = {sutun: satir[sutun].strip() for sutun in CSV_SUTUNLARI}
        if not alanlar["tutar_kurus"].isdecimal() or int(alanlar["tutar_kurus"]) == 0:
            raise ValueError("tutar_kurus sıfırdan büyük bir tam sayı olmalı")

        hesap_adi = formul_korumasi_kaldir(alanlar["hesap"])
        hesaplar = self.db.execute(
            select(HesapDB).where(
                HesapDB.kullanici_id == self.kullanici_id, HesapDB.ad == hesap_adi
            )
        ).scalars().all()
        if len(hesaplar) != 1:
            raise ValueError("hesap bulunamadı ya da aynı adda birden fazla hesap var")

        kategori_adi = formul_korumasi_kaldir(alanlar["kategori"])
        kategoriler = [
            kategori
            for kategori in self.kategoriler()
            if kategori.ad == kategori_adi and kategori.tur == alanlar["tur"]
        ]
        if len(kategoriler) != 1:
            raise ValueError("kategori bulunamadı ya da aynı adda birden fazla kategori var")

        try:
            veri = IslemGirdisi(
                hesap_id=hesaplar[0].id,
                kategori_id=kategoriler[0].id,
                tutar_kurus=int(alanlar["tutar_kurus"]),
                tarih=alanlar["tarih"],
                aciklama=formul_korumasi_kaldir(alanlar["aciklama"]),
            )
        except ValueError:
            raise ValueError("tarih ya da açıklama geçersiz") from None
        return IslemDB(kullanici_id=self.kullanici_id, **veri.model_dump())

    def csv_ice_aktar(self, satirlar: list[dict]) -> int:
        """Ya bütün satırları ekler ya hiçbirini: tek hatalı satır hepsini durdurur."""
        if len(satirlar) > CSV_SATIR_SINIRI:
            raise HTTPException(
                status_code=413, detail=f"Bir seferde en fazla {CSV_SATIR_SINIRI} işlem aktarılabilir"
            )
        islemler = []
        hatalar = []
        for satir_no, satir in enumerate(satirlar, start=2):  # 1. satır başlıktır
            try:
                islemler.append(self._csv_satirini_cevir(satir))
            except ValueError as hata:
                hatalar.append(f"Satır {satir_no}: {hata}")
        if hatalar:
            raise HTTPException(status_code=422, detail=" · ".join(hatalar[:20]))
        self.db.add_all(islemler)
        self.db.commit()
        return len(islemler)

    # --- Bütçeler ve aylık rapor ---

    def _aylik_toplamlar(self, ay: str):
        """Ayın işlemlerini kategoriye göre toplayan alt sorgu (func.sum + group_by)."""
        return (
            select(IslemDB.kategori_id, func.sum(IslemDB.tutar_kurus).label("toplam"))
            .where(
                IslemDB.kullanici_id == self.kullanici_id,
                # ISO tarihler metin olarak karşılaştırılınca da zaman sırasını verir.
                IslemDB.tarih >= f"{ay}-01",
                IslemDB.tarih <= f"{ay}-31",
            )
            .group_by(IslemDB.kategori_id)
            .subquery()
        )

    def butceler(self, ay: str) -> list[dict]:
        ay_dogrula(ay)
        toplamlar = self._aylik_toplamlar(ay)
        stmt = (
            select(ButceDB, KategoriDB.ad, func.coalesce(toplamlar.c.toplam, 0))
            .join(KategoriDB, KategoriDB.id == ButceDB.kategori_id)
            .outerjoin(toplamlar, toplamlar.c.kategori_id == ButceDB.kategori_id)
            .where(ButceDB.kullanici_id == self.kullanici_id, ButceDB.ay == ay)
            .order_by(KategoriDB.ad)
        )
        return [
            {
                "id": butce.id,
                "kategori_id": butce.kategori_id,
                "kategori_adi": kategori_adi,
                "ay": butce.ay,
                "sinir_kurus": butce.sinir_kurus,
                "harcanan_kurus": harcanan,
                "yuzde": yuzde_hesapla(harcanan, butce.sinir_kurus),
            }
            for butce, kategori_adi, harcanan in self.db.execute(stmt)
        ]

    def butce_ekle(self, veri: ButceGirdisi) -> dict:
        self._gider_kategorisi(veri.kategori_id)
        cift_butce_hatasi = HTTPException(
            status_code=409, detail="Bu kategori ve ay için bütçe zaten var"
        )
        mevcut = self.db.scalar(
            select(ButceDB).where(
                ButceDB.kullanici_id == self.kullanici_id,
                ButceDB.kategori_id == veri.kategori_id,
                ButceDB.ay == veri.ay,
            )
        )
        if mevcut is not None:
            raise cift_butce_hatasi
        butce = ButceDB(kullanici_id=self.kullanici_id, **veri.model_dump())
        self.db.add(butce)
        try:
            self.db.commit()
        except IntegrityError:
            # Son güvence: uygulama denetimi atlansa bile UNIQUE kısıtı çift kaydı engeller.
            self.db.rollback()
            raise cift_butce_hatasi from None
        return next(satir for satir in self.butceler(veri.ay) if satir["id"] == butce.id)

    def aylik_rapor(self, ay: str) -> dict:
        """Gelir, gider ve kategori harcamalarını tek SQL sorgusuyla hesaplar."""
        ay_dogrula(ay)
        toplamlar = self._aylik_toplamlar(ay)
        stmt = (
            select(KategoriDB, func.coalesce(toplamlar.c.toplam, 0), ButceDB.sinir_kurus)
            .outerjoin(toplamlar, toplamlar.c.kategori_id == KategoriDB.id)
            .outerjoin(
                ButceDB,
                and_(
                    ButceDB.kategori_id == KategoriDB.id,
                    ButceDB.kullanici_id == self.kullanici_id,
                    ButceDB.ay == ay,
                ),
            )
            # Yalnız o ay işlemi ya da bütçesi olan kategoriler rapora girer.
            .where(or_(toplamlar.c.toplam.is_not(None), ButceDB.id.is_not(None)))
            .order_by(KategoriDB.ad)
        )
        gelir = gider = 0
        kategoriler = []
        for kategori, toplam, sinir_kurus in self.db.execute(stmt):
            if kategori.tur == "gelir":
                gelir += toplam
                continue
            gider += toplam
            kategoriler.append(
                {
                    "kategori_id": kategori.id,
                    "kategori_adi": kategori.ad,
                    "harcanan_kurus": toplam,
                    "butce_kurus": sinir_kurus,
                    "yuzde": yuzde_hesapla(toplam, sinir_kurus),
                }
            )
        return {
            "ay": ay,
            "toplam_gelir_kurus": gelir,
            "toplam_gider_kurus": gider,
            "net_kurus": gelir - gider,
            "kategoriler": kategoriler,
        }

    # --- Yinelenen işlemler ---

    def _plan_sozlugu(self, plan: YinelenenIslemDB) -> dict:
        return {
            "id": plan.id,
            "hesap_id": plan.hesap_id,
            "hesap_adi": plan.hesap.ad,
            "kategori_id": plan.kategori_id,
            "kategori_adi": plan.kategori.ad,
            "tutar_kurus": plan.tutar_kurus,
            "aciklama": plan.aciklama,
            "gun": plan.gun,
            "baslangic_ayi": plan.baslangic_ayi,
            "aktif": plan.aktif,
        }

    def yinelenen_islemler(self) -> list[dict]:
        stmt = (
            select(YinelenenIslemDB)
            .where(YinelenenIslemDB.kullanici_id == self.kullanici_id)
            .order_by(YinelenenIslemDB.id)
        )
        return [self._plan_sozlugu(plan) for plan in self.db.execute(stmt).scalars()]

    def yinelenen_islem_ekle(self, veri: YinelenenIslemGirdisi) -> dict:
        self._hesap(veri.hesap_id)
        self._gider_kategorisi(veri.kategori_id)
        plan = YinelenenIslemDB(kullanici_id=self.kullanici_id, **veri.model_dump())
        self.db.add(plan)
        self.db.commit()
        return self._plan_sozlugu(plan)

    def yinelenen_islem_durdur(self, plan_id: int) -> None:
        plan = self.db.get(YinelenenIslemDB, plan_id)
        if plan is None or plan.kullanici_id != self.kullanici_id:
            raise HTTPException(status_code=404, detail="Yinelenen işlem bulunamadı")
        plan.aktif = False
        self.db.commit()

    def yinelenenleri_uret(self, ay: str) -> int:
        """Aktif planların o aya ait işlemlerini oluşturur; var olanı yeniden eklemez.

        Denetim ve ekleme tek transaction'dadır: BEGIN IMMEDIATE sayesinde API ile
        worker aynı anda çalışsa da biri diğerini bekler ve kaydı görüp atlar.
        """
        ay_dogrula(ay)
        yil, ay_no = int(ay[:4]), int(ay[5:])
        ayin_son_gunu = calendar.monthrange(yil, ay_no)[1]
        planlar = self.db.execute(
            select(YinelenenIslemDB).where(
                YinelenenIslemDB.kullanici_id == self.kullanici_id,
                YinelenenIslemDB.aktif.is_(True),
                YinelenenIslemDB.baslangic_ayi <= ay,
            )
        ).scalars().all()
        olusturulan = 0
        for plan in planlar:
            mevcut = self.db.scalar(
                select(IslemDB).where(IslemDB.yinelenen_id == plan.id, IslemDB.yinelenen_ay == ay)
            )
            if mevcut is not None:
                continue
            gun = min(plan.gun, ayin_son_gunu)  # 31. gün, kısa aylarda ayın son gününe alınır
            self.db.add(
                IslemDB(
                    kullanici_id=self.kullanici_id,
                    hesap_id=plan.hesap_id,
                    kategori_id=plan.kategori_id,
                    tutar_kurus=plan.tutar_kurus,
                    tarih=f"{ay}-{gun:02d}",
                    aciklama=plan.aciklama,
                    yinelenen_id=plan.id,
                    yinelenen_ay=ay,
                )
            )
            olusturulan += 1
        self.db.commit()
        return olusturulan
