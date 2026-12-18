"""FastAPI uygulama giris noktasi."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import orm_modeller  # noqa: F401 - metadata kaydi
from app.rotalar import auth, butceler, hesaplar, islemler, kategoriler, raporlar, yonetim, yinelenen
from app.veritabani import Base, engine

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Kisisel Butce Takibi", version="1.0.0",
              description="Kullaniciya ozel hesap, islem ve aylik butce API'si")


@app.middleware("http")
async def guvenlik_basliklari(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
                   expose_headers=["X-Toplam-Kayit"])

for router in (auth.router, hesaplar.router, kategoriler.router, islemler.router,
               butceler.router, raporlar.router, yonetim.router, yinelenen.router):
    app.include_router(router)


@app.get("/saglik", tags=["Sistem"])
def saglik():
    return {"durum": "calisiyor"}
