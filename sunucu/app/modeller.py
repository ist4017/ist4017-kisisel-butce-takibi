"""API'nin Pydantic modelleri.

Python tarafında alan adları snake_case, JSON tarafında camelCase'dir.
Bütün para alanları kuruş cinsinden tam sayıdır.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel

HesapTuru = Literal["nakit", "banka", "kredi"]
IslemTuru = Literal["gelir", "gider"]

AY_DESENI = r"^\d{4}-(0[1-9]|1[0-2])$"


class KamelModel(BaseModel):
    """snake_case alanları camelCase JSON'a bağlayan taban sınıf."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class KullaniciKayit(KamelModel):
    kullanici_adi: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_.-]+$")
    sifre: str = Field(min_length=8, max_length=72)

    @field_validator("sifre")
    @classmethod
    def sifre_72_bayti_asmasin(cls, deger: str) -> str:
        # bcrypt sınırı karakter değil bayttır; "ş" gibi harfler 2 bayt tutar.
        if len(deger.encode("utf-8")) > 72:
            raise ValueError("Şifre en fazla 72 bayt olabilir")
        return deger


class Kullanici(KamelModel):
    """Dışa dönen kullanıcı; şifre özeti hiçbir cevapta yer almaz."""

    id: int
    kullanici_adi: str
    rol: Literal["kullanici", "yonetici"]


class Token(BaseModel):
    """OAuth2 standardı snake_case alan adı beklediği için KamelModel'den türemez."""

    access_token: str
    token_type: str = "bearer"


class HesapGirdisi(KamelModel):
    ad: str = Field(min_length=1, max_length=80)
    tur: HesapTuru
    acilis_kurus: int = Field(ge=0)


class HesapCiktisi(HesapGirdisi):
    id: int
    bakiye_kurus: int


class KategoriGirdisi(KamelModel):
    ad: str = Field(min_length=1, max_length=80)
    tur: IslemTuru


class KategoriCiktisi(KategoriGirdisi):
    id: int
    kullanici_id: int | None
    varsayilan: bool


class IslemGirdisi(KamelModel):
    hesap_id: int
    kategori_id: int
    tutar_kurus: int = Field(gt=0)
    tarih: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    aciklama: str = Field(default="", max_length=240)

    @field_validator("tarih")
    @classmethod
    def tarih_takvimde_olsun(cls, deger: str) -> str:
        date.fromisoformat(deger)  # 2026-02-30 gibi olmayan günlerde ValueError fırlatır
        return deger


class IslemCiktisi(IslemGirdisi):
    id: int
    kategori_adi: str
    hesap_adi: str
    tur: IslemTuru


class ButceGirdisi(KamelModel):
    kategori_id: int
    ay: str = Field(pattern=AY_DESENI)
    sinir_kurus: int = Field(gt=0)


class ButceCiktisi(ButceGirdisi):
    id: int
    kategori_adi: str
    harcanan_kurus: int
    yuzde: int


class AylikKategori(KamelModel):
    kategori_id: int
    kategori_adi: str
    harcanan_kurus: int
    butce_kurus: int | None
    yuzde: int


class AylikRapor(KamelModel):
    ay: str
    toplam_gelir_kurus: int
    toplam_gider_kurus: int
    net_kurus: int
    kategoriler: list[AylikKategori]


class YinelenenIslemGirdisi(KamelModel):
    hesap_id: int
    kategori_id: int
    tutar_kurus: int = Field(gt=0)
    aciklama: str = Field(default="", max_length=240)
    gun: int = Field(ge=1, le=31)
    baslangic_ayi: str = Field(pattern=AY_DESENI)


class YinelenenIslemCiktisi(YinelenenIslemGirdisi):
    id: int
    kategori_adi: str
    hesap_adi: str
    aktif: bool


class YonetimOzeti(KamelModel):
    kullanici_sayisi: int
    hesap_sayisi: int
    islem_sayisi: int
