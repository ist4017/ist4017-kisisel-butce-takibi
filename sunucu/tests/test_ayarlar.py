"""SECRET_KEY doğrulaması: kısa ve örnek değerler reddedilir."""
import pytest
from pydantic import ValidationError

from app.ayarlar import Ayarlar


def test_kisa_anahtar_reddedilir():
    with pytest.raises(ValidationError):
        Ayarlar(_env_file=None, secret_key="kisa")


def test_ornek_anahtar_reddedilir():
    with pytest.raises(ValidationError):
        Ayarlar(_env_file=None, secret_key="replace-with-a-long-random-development-key")


def test_uzun_rastgele_anahtar_kabul_edilir():
    assert Ayarlar(_env_file=None, secret_key="x" * 40).secret_key == "x" * 40
