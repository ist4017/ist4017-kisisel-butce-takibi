"""Uygulama giriş noktası: FastAPI nesnesini oluşturur, router'ları bağlar."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import orm_modeller  # noqa: F401  (ORM modellerinin Base'e kaydı için)
from app.guvenlik_basliklari import GuvenlikBasliklariMiddleware
from app.rotalar import auth, butceler, hesaplar, islemler, kategoriler, raporlar, yinelenen, yonetim
from app.veritabani import Base, engine

app = FastAPI(
    title="Kişisel Bütçe Takibi API",
    version="1.0.0",
    description="Kullanıcıya özel hesap, işlem ve aylık bütçe API'si",
)

# Tablolar yoksa oluşturulur; var olan bir tablo güncellenmez.
Base.metadata.create_all(engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Toplam-Kayit"],
)
# Son eklenen middleware en dıştadır; başlıklar CORS cevaplarına da eklenir.
app.add_middleware(GuvenlikBasliklariMiddleware)

app.include_router(auth.router)
app.include_router(hesaplar.router)
app.include_router(kategoriler.router)
app.include_router(islemler.router)
app.include_router(butceler.router)
app.include_router(raporlar.router)
app.include_router(yonetim.router)
app.include_router(yinelenen.router)


@app.get("/saglik", tags=["Sistem"])
def saglik() -> dict[str, str]:
    return {"durum": "calisiyor"}
