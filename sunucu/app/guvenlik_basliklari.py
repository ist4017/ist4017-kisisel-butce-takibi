"""Her cevaba güvenlik başlıklarını ekleyen middleware."""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class GuvenlikBasliklariMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        cevap = await call_next(request)
        # Tarayıcının içerik türünü tahmin etmesini engeller.
        cevap.headers["X-Content-Type-Options"] = "nosniff"
        # Sayfanın başka bir sitede çerçeveye gömülmesini engeller (clickjacking).
        cevap.headers["X-Frame-Options"] = "DENY"
        # Başka siteye giderken yalnız kökeni paylaşır, tam yolu sızdırmaz.
        cevap.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        # Uygulamanın kullanmadığı tarayıcı özelliklerini kapatır.
        cevap.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
        return cevap
