"""API modelleri. JSON adlari camelCase, para alanlari integer kurustur."""
from typing import Literal

from pydantic import AliasGenerator, BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel


class ApiModel(BaseModel):
    model_config = ConfigDict(alias_generator=AliasGenerator(validation_alias=to_camel, serialization_alias=to_camel),
                              populate_by_name=True, from_attributes=True)


class KayitGirdisi(ApiModel):
    kullanici_adi: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_.-]+$")
    sifre: str = Field(min_length=8, max_length=72)


class KullaniciCiktisi(ApiModel):
    id: int
    kullanici_adi: str
    rol: Literal["kullanici", "yonetici"]


class TokenCiktisi(BaseModel):
    access_token: str
    token_type: str = "bearer"


class HesapGirdisi(ApiModel):
    ad: str = Field(min_length=1, max_length=80)
    tur: Literal["nakit", "banka", "kredi"]
    acilis_kurus: int = Field(ge=0)


class HesapCiktisi(ApiModel):
    id: int
    ad: str
    tur: Literal["nakit", "banka", "kredi"]
    acilis_kurus: int
    bakiye_kurus: int


class KategoriGirdisi(ApiModel):
    ad: str = Field(min_length=1, max_length=80)
    tur: Literal["gelir", "gider"]


class KategoriCiktisi(ApiModel):
    id: int
    kullanici_id: int | None
    ad: str
    tur: Literal["gelir", "gider"]
    varsayilan: bool = False


class IslemGirdisi(ApiModel):
    hesap_id: int = Field(gt=0)
    kategori_id: int = Field(gt=0)
    tutar_kurus: int = Field(gt=0)
    tarih: str = Field(min_length=10, max_length=10, pattern=r"^\d{4}-\d{2}-\d{2}$")
    aciklama: str = Field(default="", max_length=240)

    @field_validator("tarih")
    @classmethod
    def tarih_gercek_mi(cls, value: str) -> str:
        from datetime import date
        date.fromisoformat(value)
        return value


class IslemCiktisi(ApiModel):
    id: int
    hesap_id: int
    kategori_id: int
    kategori_adi: str
    tur: Literal["gelir", "gider"]
    tutar_kurus: int
    tarih: str
    aciklama: str
    hesap_adi: str = ""


class ButceGirdisi(ApiModel):
    kategori_id: int = Field(gt=0)
    ay: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    sinir_kurus: int = Field(gt=0)

    @field_validator("ay")
    @classmethod
    def ay_gercek_mi(cls, value: str) -> str:
        from datetime import date
        date.fromisoformat(value + "-01")
        return value


class ButceCiktisi(ApiModel):
    id: int
    kategori_id: int
    kategori_adi: str
    ay: str
    sinir_kurus: int
    harcanan_kurus: int = 0
    yuzde: int = 0


class AylikKategori(ApiModel):
    kategori_id: int
    kategori_adi: str
    harcanan_kurus: int
    butce_kurus: int | None
    yuzde: int


class AylikRapor(ApiModel):
    ay: str
    toplam_gelir_kurus: int
    toplam_gider_kurus: int
    net_kurus: int
    kategoriler: list[AylikKategori]


class YinelenenIslemGirdisi(ApiModel):
    hesap_id: int = Field(gt=0)
    kategori_id: int = Field(gt=0)
    tutar_kurus: int = Field(gt=0)
    aciklama: str = Field(default="", max_length=240)
    gun: int = Field(ge=1, le=31)
    baslangic_ayi: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")

    @field_validator("baslangic_ayi")
    @classmethod
    def baslangic_ayi_gercek_mi(cls, value: str) -> str:
        from datetime import date
        date.fromisoformat(value + "-01")
        return value


class YinelenenIslemCiktisi(ApiModel):
    id: int
    hesap_id: int
    kategori_id: int
    kategori_adi: str
    hesap_adi: str
    tutar_kurus: int
    aciklama: str
    gun: int
    baslangic_ayi: str
    aktif: bool


class YonetimOzeti(ApiModel):
    kullanici_sayisi: int
    hesap_sayisi: int
    islem_sayisi: int
