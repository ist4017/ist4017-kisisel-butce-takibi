"""Giriş uç noktası için sabit pencereli hız sınırlayıcı.

Sayaç tek sürecin belleğinde tutulur; sunucu yeniden başlayınca sıfırlanır.
"""

import time

from fastapi import HTTPException, Request, status

from app.ayarlar import get_ayarlar

# anahtar: istemci IP'si; değer: (penceredeki deneme sayısı, pencerenin başlangıcı)
hiz_siniri_deposu: dict[str, tuple[int, float]] = {}


def hiz_sinirlayici(request: Request) -> None:
    """`/auth/token` rotasına Depends ile bağlanır; sınır aşılırsa 429 fırlatır."""
    ayarlar = get_ayarlar()
    anahtar = request.client.host if request.client else "bilinmeyen"
    simdi = time.time()

    sayac, pencere_baslangici = hiz_siniri_deposu.get(anahtar, (0, simdi))
    if simdi - pencere_baslangici >= ayarlar.hiz_siniri_pencere_saniye:
        sayac, pencere_baslangici = 0, simdi

    sayac += 1
    hiz_siniri_deposu[anahtar] = (sayac, pencere_baslangici)

    if sayac > ayarlar.hiz_siniri_max_deneme:
        kalan_saniye = ayarlar.hiz_siniri_pencere_saniye - (simdi - pencere_baslangici)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Çok fazla deneme yapıldı, lütfen daha sonra tekrar deneyin",
            headers={"Retry-After": str(max(int(kalan_saniye), 1))},
        )
