# Çetele – Kişisel Bütçe Takibi

IST4017 Web Programlama 2026–2027 Güz dönem projesi, Proje 5.

Kullanıcı hesaplarını tanımlar, gelir ve giderlerini kategorilere göre kaydeder, her kategoriye aylık
sınır koyar. Harcama sınırın %80'ini geçince çubuk turuncuya, %100'ünü geçince kırmızıya döner.

| Katman | Teknoloji |
|---|---|
| Ön yüz (`istemci/`) | React 19, TypeScript, React Router, Vite, düz CSS |
| Arka uç (`sunucu/`) | Python, FastAPI, Pydantic 2, SQLAlchemy 2, SQLite |
| Kimlik doğrulama | bcrypt, PyJWT, OAuth2 password akışı |
| Test ve dağıtım | pytest, Docker Compose, GitHub Actions |

## Deneme hesapları

| Rol | Kullanıcı adı | Şifre | Ne yapabilir? |
|---|---|---|---|
| Yönetici | `yonetici` | `Yonetici123!` | Varsayılan kategorileri yönetir, anonim sayıları görür |
| Kullanıcı | `ogrenci1` | `Ogrenci123!` | Kendi hesap, işlem ve bütçelerini yönetir |
| Kullanıcı | `ogrenci2` | `Ogrenci456!` | Aynı rol; sahiplik denemeleri için ikinci kişi |

Yönetici, kullanıcıların işlemlerini göremez. Bu bilinçli bir gizlilik kararıdır.

## Kurulum

Önce depoyu indirin:

```
git clone https://github.com/ist4017/ist4017-kisisel-butce-takibi.git
cd ist4017-kisisel-butce-takibi
```

Sonra iki yoldan birini seçin. İkisi de 5173 portunu kullanır, aynı anda çalıştırmayın.

### Yol 1: Docker

Gereken: Docker Desktop (ya da Docker Engine ve Compose eklentisi).

1. Depo kökünde, içinde rastgele bir `SECRET_KEY` olan `.env` dosyasını oluşturun.

   Windows (PowerShell):

   ```powershell
   "SECRET_KEY=$([guid]::NewGuid().ToString('N'))" | Out-File .env -Encoding ascii
   ```

   macOS / Linux:

   ```bash
   echo "SECRET_KEY=$(openssl rand -hex 32)" > .env
   ```

2. Uygulamayı başlatın. Demo verisi kendiliğinden yüklenir.

   ```
   docker compose up -d --build
   ```

3. <http://localhost:5173> adresini açın.

Durdurmak için `docker compose stop`, veritabanıyla birlikte silmek için `docker compose down -v`.

### Yol 2: Python ve Node ile

Gereken: Python 3.12 ya da üstü, Node.js 24 LTS (24.13 ya da üstü). Proje Node 22.19 ile de derlenip
çalıştı, ama `npm ci` bu sürümde `EBADENGINE` uyarısı verir. İki terminal açık kalır.

**1. terminal – sunucu** (depo kökünden başlayın)

Windows (PowerShell):

```powershell
cd sunucu
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
"SECRET_KEY=$([guid]::NewGuid().ToString('N'))" | Out-File .env -Encoding ascii
.\.venv\Scripts\python -m app.tohum
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

macOS / Linux:

```bash
cd sunucu
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
echo "SECRET_KEY=$(openssl rand -hex 32)" > .env
python -m app.tohum
uvicorn app.main:app --reload
```

API <http://localhost:8000> adresinde, etkileşimli dokümanı <http://localhost:8000/docs> adresinde açılır.

**2. terminal – istemci** (depo kökünden başlayın)

```
cd istemci
npm ci
npm run dev
```

Uygulama <http://localhost:5173> adresinde açılır.

`SECRET_KEY` dışındaki ayarlar isteğe bağlıdır; hepsi [`sunucu/.env.example`](sunucu/.env.example)
dosyasındadır. Tohum betiği yeniden çalıştırılabilir, var olan kaydı çoğaltmaz.

### Sorun çıkarsa

- **`.venv\Scripts` klasörü oluşmadı:** `python` komutu MSYS2'nin Python'unu açıyordur. Sanal ortamı
  python.org sürümünün tam yoluyla kurun; örneğin 3.13 için:
  `& "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" -m venv .venv`
- **Vite 5174 portunda açıldı:** 5173 doludur, büyük ihtimalle Docker sürümü çalışıyordur. Sunucu yalnız
  5173'ten gelen isteklere izin verir; önce `docker compose stop` ile portu boşaltın.
- **Girişte `429` geldi:** Bir dakikada 5'ten fazla giriş isteği yapılmıştır; başarılı girişler de sayılır.
  Bir dakika bekleyin.

## Testler

`sunucu` klasöründe:

```powershell
.\.venv\Scripts\python -m pytest -q
```

macOS / Linux'ta sanal ortam açıkken `python -m pytest -q`. 83 test vardır. Bellek içi veritabanı
kullanırlar; `butce.db` dosyasına dokunmazlar ve `.env` gerektirmezler.

`istemci` klasöründe tip denetimi ve derleme:

```
npm run build
```

## API özeti

Tutarlar kuruş cinsinden tam sayıdır (12,50 ₺ → `1250`). Aylar `2026-12`, tarihler `2026-12-26` biçimindedir.

| Metot ve yol | Yetki | Açıklama |
|---|---|---|
| `POST /auth/kayit` | Herkes | Yeni kullanıcı; ad alınmışsa `409` |
| `POST /auth/token` | Herkes | Giriş, JWT döner; yanlış bilgide `401`, çok denemede `429` |
| `DELETE /auth/ben` | Giriş | Kendi hesabını bütün verisiyle siler |
| `GET, POST /hesaplar` | Giriş | Hesapları güncel bakiyeyle listeler, yeni hesap ekler |
| `PUT, DELETE /hesaplar/{id}` | Giriş, sahip | Hesabı günceller ya da işlemleriyle birlikte siler |
| `GET, POST /kategoriler` | Giriş | Varsayılan ve kendi kategorileri; aynısı varsa `409` |
| `GET /islemler` | Giriş | `baslangic`, `bitis`, `hesapId`, `kategoriId`, `tur`, `sayfa`, `boyut`; toplam `X-Toplam-Kayit` başlığında |
| `POST /islemler` | Giriş | Yeni işlem; tutar sıfır ya da negatifse `422` |
| `GET, PUT, DELETE /islemler/{id}` | Giriş, sahip | Tek işlemi okur, günceller, siler |
| `GET /islemler/csv/disari-aktar` | Giriş | Bütün işlemleri CSV olarak indirir |
| `POST /islemler/csv/ice-aktar` | Giriş | CSV'den toplu işlem ekler; bir satır hatalıysa hiçbiri eklenmez |
| `GET /butceler?ay=` | Giriş | Ayın bütçeleri ve doluluk yüzdeleri |
| `POST /butceler` | Giriş | Yeni bütçe; aynı kategori ve ay için ikincisi `409` |
| `GET /raporlar/aylik?ay=` | Giriş | Gelir, gider, net ve kategori başına harcama |
| `GET, POST /yinelenen` | Giriş | Aylık tekrarlayan gider planları |
| `POST /yinelenen/uret?ay=` | Giriş | Planların o ayki işlemlerini oluşturur; tekrarı çoğaltmaz |
| `DELETE /yinelenen/{id}` | Giriş, sahip | Planı durdurur; eski işlemler kalır |
| `GET /yonetim/ozet` | Yönetici | Yalnız kullanıcı, hesap ve işlem sayıları |
| `GET, POST /yonetim/kategoriler` | Yönetici | Varsayılan kategoriler |
| `PUT /yonetim/kategoriler/{id}` | Yönetici | Varsayılan kategoriyi günceller |
| `GET /saglik` | Herkes | Sunucu ayakta mı? |

- `401`: token yok, bozuk ya da süresi dolmuş.
- `403`: token geçerli, ama rol yetmiyor (yalnız `/yonetim`).
- `404`: kayıt yok **ya da başkasına ait**. `403` dönseydi kaydın var olduğu anlaşılırdı.

## Ek puan maddeleri nasıl denenir?

**E1 – Güvenlik sertleştirme.** Tehdit modeli: [`docs/tehdit-modeli.md`](docs/tehdit-modeli.md).
- Hız sınırı: giriş ekranında bir dakika içinde 6 kez yanlış şifre girin; altıncısı `429` alır.
- Güvenlik başlıkları: `curl.exe -i http://localhost:8000/saglik` (Docker'da
  `http://localhost:5173/api/saglik`). macOS / Linux'ta `curl`.
- Hesap silme: yeni bir hesap açın, sağ üstten Profil sayfasına girip "Hesabımı kalıcı olarak sil"
  düğmesine basın. Aynı bilgilerle artık giriş yapılamaz.

**E2 – Docker ve GitHub Actions.** Yol 1'deki `docker compose up -d --build` sunucuyu, worker'ı ve nginx
arkasındaki derlenmiş istemciyi başlatır. `docker compose down` ve ardından `docker compose up -d` sonrasında
kayıtlar durur, çünkü SQLite dosyası bir hacimdedir. Her push'ta testler, istemci derlemesi ve imaj derlemesi
çalışır: [`ci.yml`](.github/workflows/ci.yml), sonuçlar deponun Actions sekmesinde.

**E3 – SQL ile toplama.** Genel bakış sayfası ve `GET /raporlar/aylik`, toplamları `func.sum` ve `group_by`
ile tek sorguda alır ([`servis.py`](sunucu/app/servis.py) içinde `_aylik_toplamlar` ve `aylik_rapor`).
Bütçe tekilliğini `uq_butce_kullanici_kategori_ay` kısıtı da korur: `/docs` üzerinden aynı bütçeyi iki kez
gönderin, ikincisi `409` döner.

**E4 – CSV.** İşlemler sayfasındaki "CSV indir" ve "CSV içe aktar" düğmeleri. `ogrenci1` ile denemek için
aşağıdaki metni UTF-8 bir `.csv` dosyasına kaydedip içe aktarın; `tutar_kurus` alanını `abc` yaparsanız
satır numarasıyla `422` alırsınız.

```csv
tarih,tur,hesap,kategori,tutar_kurus,aciklama
2026-12-10,gider,Vadesiz hesap,Market,4500,Pazar alışverişi
2026-12-11,gelir,Vadesiz hesap,Burs,30000,Aralık bursu
```

**E5 – Tekrarlayan işlemler.** Tekrarlayanlar sayfasında bir plan ekleyip "Bu ayı şimdi oluştur" düğmesine
basın; işlem listede görünür. Düğmeye yeniden basınca ikinci kayıt oluşmaz. Aynı işi arka planda worker
saatte bir yapar: Docker'da kendiliğinden çalışır (`docker compose logs worker`), Yol 2'de üçüncü bir
terminalde, `sunucu` klasöründe `.\.venv\Scripts\python -m app.worker` ile başlatılır.

## Klasör yapısı

```
sunucu/
  app/
    main.py            uygulama girişi, middleware ve rotaların bağlanması
    rotalar/           HTTP uç noktaları
    servis.py          iş kuralları, sahiplik denetimi, sorgular
    modeller.py        Pydantic girdi ve çıktı modelleri
    orm_modeller.py    tablolar ve kısıtlar
    tohum.py           demo verisi
    worker.py          tekrarlayan işlemleri üreten süreç
  tests/               pytest testleri
istemci/
  src/
    api/               sunucuya giden istekler
    context/, hooks/   oturum bilgisi ve veri yükleme
    bilesenler/        ortak parçalar, korumalı rota
    sayfalar/          ekranlar
docs/tehdit-modeli.md
docker-compose.yml
```

## Bilinçli sapma

Zorunlu gereksinim Z7, aylık özetin işlemler çekilip Python ile toplanmasını tarif eder. Bu projede toplamı
SQL hesaplar, çünkü E3 maddesi bunu ister. Sonuç aynıdır; veritabanından her işlem yerine kategori başına
tek satır gelir.

## Bilinen eksikler

Zorunlu maddelerin (Z1–Z8) hepsi yapıldı; Z7'deki sapma yukarıda açıklandı. Aşağıdakiler proje
belgesinde istenmeyen, kapsam dışı bırakılan özelliklerdir:

- Bütçeler ve kullanıcının kendi kategorileri eklendikten sonra düzenlenemez ve silinemez.
- Varsayılan kategoriler düzenlenebilir ama silinemez.
- Tekrarlayan planlar yalnız gider içindir; durdurulan plan yeniden başlatılamaz.
- Şifre değiştirme ve şifre sıfırlama yoktur.
- Tek para birimi vardır (₺); hesaplar arası aktarım ayrı bir işlem türü değildir.

Güvenlikle ilgili kalan riskler eksik özellik değildir; [tehdit modelinin](docs/tehdit-modeli.md) son
bölümünde ayrıca listelenir.
