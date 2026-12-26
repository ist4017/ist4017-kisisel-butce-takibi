FROM python:3.12-slim
WORKDIR /uygulama

# Kapsayıcı root ile çalışmaz; bir açık istismar edilse bile yetki sınırlı kalır.
RUN useradd --create-home --shell /bin/bash uygulamaci \
    && chown uygulamaci:uygulamaci /uygulama

# Bağımlılıklar koddan önce kopyalanır: yalnız kod değişince pip install yeniden çalışmaz.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=uygulamaci:uygulamaci app/ app/

# SQLite dosyasının hacmi buraya bağlanır; dizin yazılabilir olarak hazırlanır.
RUN mkdir -p veri && chown uygulamaci:uygulamaci veri

USER uygulamaci
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
