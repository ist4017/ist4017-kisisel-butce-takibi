import { useState, type FormEvent } from 'react';
import { Link, useNavigate, useParams } from 'react-router';
import {
  hesaplariGetir,
  islemEkle,
  islemGetir,
  islemGuncelle,
  kategorileriGetir,
} from '../api/butce.ts';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { useOturum } from '../hooks/useOturum.ts';
import { useVeri } from '../hooks/useVeri.ts';
import type { Hesap, Islem, IslemTuru, Kategori } from '../tipler.ts';
import {
  bugununTarihi,
  hataMesaji,
  kurusaCevir,
  kurustanMetne,
  TUTAR_HATASI,
} from '../yardimci.ts';

// Ekleme (/islemler/yeni) ve düzenleme (/islemler/:id) aynı sayfayı kullanır.
export function IslemFormu() {
  const { id } = useParams();
  const { token } = useOturum();
  const baslik = id ? 'İşlemi düzenle' : 'Yeni işlem ekle';

  const durum = useVeri(
    (signal) =>
      Promise.all([
        hesaplariGetir(token, signal),
        kategorileriGetir(token, signal),
        id ? islemGetir(token, id, signal) : null,
      ]),
    [token, id],
  );

  return (
    <div className="narrow-page">
      <div className="breadcrumb">
        <Link to="/islemler">İşlemler</Link>
        <span>/</span>
        {baslik}
      </div>
      <div className="page-heading">
        <div>
          <h1>{baslik}</h1>
          <p>Kaydettiğin tutar seçtiğin hesabın bakiyesine hemen yansır.</p>
        </div>
      </div>
      {durum.tur === 'yukleniyor' && <Yukleniyor />}
      {durum.tur === 'hata' && <HataMesaji mesaj={durum.mesaj} />}
      {durum.tur === 'basarili' && (
        <section className="panel">
          {durum.veri[0].length === 0 ? (
            <div className="empty-state">
              <h3>Önce bir hesap ekle</h3>
              <p>Her işlem bir hesaba yazılır, senin henüz hesabın yok.</p>
              <Link className="button button-dark" to="/hesaplar">
                Hesap ekle
              </Link>
            </div>
          ) : (
            <Form hesaplar={durum.veri[0]} kategoriler={durum.veri[1]} islem={durum.veri[2]} />
          )}
        </section>
      )}
    </div>
  );
}

interface FormProps {
  hesaplar: Hesap[];
  kategoriler: Kategori[];
  islem: Islem | null; // null ise yeni işlem eklenir
}

function Form({ hesaplar, kategoriler, islem }: FormProps) {
  const { token } = useOturum();
  const navigate = useNavigate();
  const [tur, setTur] = useState<IslemTuru>(islem?.tur ?? 'gider');
  const [hesapId, setHesapId] = useState(islem?.hesapId ?? hesaplar[0].id);
  const [kategoriId, setKategoriId] = useState(islem?.kategoriId ?? 0); // 0: seçilmedi
  // Tutar metin olarak tutulur, yalnız gönderirken kuruşa çevrilir.
  const [tutar, setTutar] = useState(islem ? kurustanMetne(islem.tutarKurus) : '');
  const [tarih, setTarih] = useState(islem?.tarih ?? bugununTarihi());
  const [aciklama, setAciklama] = useState(islem?.aciklama ?? '');
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);

  function turDegistir(yeniTur: IslemTuru) {
    if (yeniTur === tur) return;
    setTur(yeniTur);
    setKategoriId(0); // eski kategori yeni türe ait değildir
  }

  async function submitEt(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const tutarKurus = kurusaCevir(tutar);
    if (!tutarKurus) {
      setHata(TUTAR_HATASI); // null (geçersiz) ya da 0
      return;
    }
    setHata(null);
    setGonderiliyor(true);
    try {
      const girdi = { hesapId, kategoriId, tutarKurus, tarih, aciklama: aciklama.trim() };
      if (islem) {
        await islemGuncelle(token, islem.id, girdi);
      } else {
        await islemEkle(token, girdi);
      }
      navigate('/islemler');
    } catch (e) {
      setHata(hataMesaji(e));
      setGonderiliyor(false);
    }
  }

  return (
    <form onSubmit={submitEt} className="stack-form">
      <fieldset className="segmented">
        <legend>İşlem türü</legend>
        <button
          type="button"
          aria-pressed={tur === 'gider'}
          className={tur === 'gider' ? 'selected expense-choice' : ''}
          onClick={() => turDegistir('gider')}
        >
          Gider
        </button>
        <button
          type="button"
          aria-pressed={tur === 'gelir'}
          className={tur === 'gelir' ? 'selected income-choice' : ''}
          onClick={() => turDegistir('gelir')}
        >
          Gelir
        </button>
      </fieldset>
      <label>
        Tutar
        <div className="money-input">
          <input
            autoFocus
            required
            inputMode="decimal"
            placeholder="0,00"
            value={tutar}
            onChange={(e) => setTutar(e.target.value)}
          />
          <span>TRY</span>
        </div>
        <small>Kuruşu virgülle ayır. Örnek: 1250,50</small>
      </label>
      <div className="form-two-col">
        <label>
          Kategori
          <select
            required
            value={kategoriId || ''}
            onChange={(e) => setKategoriId(Number(e.target.value))}
          >
            <option value="" disabled>
              Kategori seç
            </option>
            {kategoriler
              .filter((kategori) => kategori.tur === tur)
              .map((kategori) => (
                <option key={kategori.id} value={kategori.id}>
                  {kategori.ad}
                </option>
              ))}
          </select>
        </label>
        <label>
          Hesap
          <select required value={hesapId} onChange={(e) => setHesapId(Number(e.target.value))}>
            {hesaplar.map((hesap) => (
              <option key={hesap.id} value={hesap.id}>
                {hesap.ad}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div className="form-two-col">
        <label>
          Tarih
          <input required type="date" value={tarih} onChange={(e) => setTarih(e.target.value)} />
        </label>
        <label>
          Açıklama
          <input
            maxLength={240}
            placeholder="Örn. haftalık alışveriş"
            value={aciklama}
            onChange={(e) => setAciklama(e.target.value)}
          />
        </label>
      </div>
      {hata && <HataMesaji mesaj={hata} />}
      <div className="form-actions">
        <Link className="button button-outline" to="/islemler">
          Vazgeç
        </Link>
        <button disabled={gonderiliyor} className="button button-dark">
          {gonderiliyor ? 'Kaydediliyor…' : islem ? 'Değişiklikleri kaydet' : 'İşlemi kaydet'}
        </button>
      </div>
    </form>
  );
}
