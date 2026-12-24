"""`.env` dosyası veya ortam değişkenlerinden yüklenen uygulama ayarları."""

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# .env.example'daki örnek değerler bu önekle başlar; gerçek anahtar olarak kabul edilmez.
YER_TUTUCU_ONEKLERI = ("replace-with", "degistirin")


class Ayarlar(BaseSettings):
    """`.env` dosyasından (yoksa ortam değişkenlerinden) okunan ayarlar."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    secret_key: str = Field(min_length=32)
    database_url: str = "sqlite:///./butce.db"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    hiz_siniri_max_deneme: int = 5
    hiz_siniri_pencere_saniye: int = 60

    @field_validator("secret_key")
    @classmethod
    def yer_tutucu_anahtari_reddet(cls, deger: str) -> str:
        if deger.lower().startswith(YER_TUTUCU_ONEKLERI):
            raise ValueError("SECRET_KEY örnek değerde bırakılamaz; rastgele bir değer üretin")
        return deger


@lru_cache
def get_ayarlar() -> Ayarlar:
    """`Ayarlar`ı bir kez oluşturup önbellekte tutar."""
    return Ayarlar()
