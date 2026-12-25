import { useRef, useState, type ChangeEvent } from 'react';
import { Link, useSearchParams } from 'react-router';
import {
  csvIndir,
  csvYukle,
  hesaplariGetir,
  islemleriGetir,
  islemSil,
  kategorileriGetir,
} from '../api/butce.ts';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { useOturum } from '../hooks/useOturum.ts';
import { useVeri } from '../hooks/useVeri.ts';
import type { Islem } from '../tipler.ts';
import { hataMesaji, tarihBicimle, tlBicimle } from '../yardimci.ts';

const SAYFA_BOYUTU = 12;

export function IslemListesi() {
  const { token } = useOturum();
  // Süzgeçler ve sayfa numarası adreste durur; yenileyince ya da geri gelince kaybolmaz.
  const [parametreler, setParametreler] = useSearchParams();
  const [hata, setHata] = useState<string | null>(null);
  const [bilgi, setBilgi] = useState<string | null>(null);
  const [yenilemeSayaci, setYenilemeSayaci] = useState(0);
  const dosyaSecici = useRef<HTMLInputElement>(null);

  const sayfa = Number(parametreler.get('sayfa')) || 1;
  const sorgu = new URLSearchParams(parametreler);
  sorgu.set('boyut', String(SAYFA_BOYUTU));

  const secenekler = useVeri(
    (signal) => Promise.all([hesaplariGetir(token, signal), kategorileriGetir(token, signal)]),
    [token],
  );
  const [hesaplar, kategoriler] = secenekler.tur === 'basarili' ? secenekler.veri : [[], []];

  const durum = useVeri(
    (signal) => islemleriGetir(token, sorgu, signal),
    [token, sorgu.toString(), yenilemeSayaci],
  );

  function suzgecDegistir(ad: string, deger: string) {
    const yeni = new URLSearchParams(parametreler);
    if (deger) {
      yeni.set(ad, deger);
    } else {
      yeni.delete(ad);
    }
    yeni.delete('sayfa'); // süzgeç değişince ilk sayfaya dönülür
    setParametreler(yeni);
  }

  function sayfayaGit(yeniSayfa: number) {
    const yeni = new URLSearchParams(parametreler);
    yeni.set('sayfa', String(yeniSayfa));
    setParametreler(yeni);
  }

  async function sil(islem: Islem) {
    if (!window.confirm(`${islem.kategoriAdi} işlemi silinsin mi?`)) return;
    setHata(null);
    try {
      await islemSil(token, islem.id);
      setYenilemeSayaci((onceki) => onceki + 1);
    } catch (e) {
      setHata(hataMesaji(e));
    }
  }

  async function disaAktar() {
    setHata(null);
    try {
      // İstek token başlığı gerektirdiği için düz bir <a href> yetmez.
      const adres = URL.createObjectURL(await csvIndir(token));
      const baglanti = document.createElement('a');
      baglanti.href = adres;
      baglanti.download = 'butce-islemleri.csv';
      baglanti.click();
      URL.revokeObjectURL(adres);
    } catch (e) {
      setHata(hataMesaji(e));
    }
  }

  async function iceAktar(e: ChangeEvent<HTMLInputElement>) {
    const girdi = e.target;
    const dosya = girdi.files?.[0];
    if (!dosya) return;
    setHata(null);
    setBilgi(null);
    try {
      const adet = await csvYukle(token, dosya);
      setBilgi(`${adet} işlem içe aktarıldı.`);
      setYenilemeSayaci((onceki) => onceki + 1);
    } catch (e) {
      setHata(hataMesaji(e));
    } finally {
      girdi.value = ''; // aynı dosya yeniden seçilebilsin
    }
  }

  return (
    <div>
      <div className="page-heading">
        <div>
          <h1>İşlemler</h1>
          <p>En yeni kayıt en üstte. Filtreler adreste durur, sayfayı yenileyince kaybolmaz.</p>
        </div>
        <div className="row-actions">
          {/* Ham dosya alanı gizlidir; düğme onu ref üzerinden açar. */}
          <input ref={dosyaSecici} type="file" accept=".csv,text/csv" hidden onChange={iceAktar} />
          <button
            type="button"
            className="button button-outline"
            onClick={() => dosyaSecici.current?.click()}
          >
            CSV içe aktar
          </button>
          <button type="button" className="button button-outline" onClick={disaAktar}>
            CSV indir
          </button>
          <Link to="/islemler/yeni" className="button button-dark">
            İşlem ekle
          </Link>
        </div>
      </div>
      {bilgi && (
        <div className="notice notice-success" role="status">
          {bilgi}
        </div>
      )}
      {hata && <HataMesaji mesaj={hata} />}

      <section className="panel filter-panel">
        <div className="filter-grid">
          <label>
            Başlangıç
            <input
              type="date"
              value={parametreler.get('baslangic') ?? ''}
              onChange={(e) => suzgecDegistir('baslangic', e.target.value)}
            />
          </label>
          <label>
            Bitiş
            <input
              type="date"
              value={parametreler.get('bitis') ?? ''}
              onChange={(e) => suzgecDegistir('bitis', e.target.value)}
            />
          </label>
          <label>
            Hesap
            <select
              value={parametreler.get('hesapId') ?? ''}
              onChange={(e) => suzgecDegistir('hesapId', e.target.value)}
            >
              <option value="">Tüm hesaplar</option>
              {hesaplar.map((hesap) => (
                <option key={hesap.id} value={hesap.id}>
                  {hesap.ad}
                </option>
              ))}
            </select>
          </label>
          <label>
            Kategori
            <select
              value={parametreler.get('kategoriId') ?? ''}
              onChange={(e) => suzgecDegistir('kategoriId', e.target.value)}
            >
              <option value="">Tüm kategoriler</option>
              {kategoriler.map((kategori) => (
                <option key={kategori.id} value={kategori.id}>
                  {kategori.ad}
                </option>
              ))}
            </select>
          </label>
          <label>
            Tür
            <select
              value={parametreler.get('tur') ?? ''}
              onChange={(e) => suzgecDegistir('tur', e.target.value)}
            >
              <option value="">Gelir ve gider</option>
              <option value="gelir">Gelir</option>
              <option value="gider">Gider</option>
            </select>
          </label>
          <button
            type="button"
            className="button button-quiet clear-filters"
            onClick={() => setParametreler({})}
          >
            Filtreleri temizle
          </button>
        </div>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <h2>Kayıtlar</h2>
        </div>
        {durum.tur === 'yukleniyor' && <Yukleniyor />}
        {durum.tur === 'hata' && <HataMesaji mesaj={durum.mesaj} />}
        {durum.tur === 'basarili' && (
          <>
            {durum.veri.islemler.length === 0 ? (
              <div className="empty-state">
                <h3>İşlem bulunamadı</h3>
                <p>Filtreleri gevşet ya da yeni bir işlem ekle.</p>
              </div>
            ) : (
              <IslemTablosu islemler={durum.veri.islemler} sil={sil} />
            )}
            <Sayfalama sayfa={sayfa} toplam={durum.veri.toplam} sayfayaGit={sayfayaGit} />
          </>
        )}
      </section>
    </div>
  );
}

interface IslemTablosuProps {
  islemler: Islem[];
  sil: (islem: Islem) => void;
}

function IslemTablosu({ islemler, sil }: IslemTablosuProps) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Tarih</th>
            <th>İşlem</th>
            <th>Hesap</th>
            <th>Tutar</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {islemler.map((islem) => (
            <tr key={islem.id}>
              <td>{tarihBicimle(islem.tarih)}</td>
              <td>
                <span className={`type-dot ${islem.tur}`} />
                <span className="transaction-title">
                  {islem.aciklama || islem.kategoriAdi}
                  <small>{islem.kategoriAdi}</small>
                </span>
              </td>
              <td>{islem.hesapAdi}</td>
              <td className={`amount ${islem.tur}`}>
                {islem.tur === 'gelir' ? '+' : '−'}
                {tlBicimle(islem.tutarKurus)}
              </td>
              <td className="table-actions">
                <Link to={`/islemler/${islem.id}`} className="text-link">
                  Düzenle
                </Link>
                <button type="button" className="link-danger" onClick={() => sil(islem)}>
                  Sil
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

interface SayfalamaProps {
  sayfa: number;
  toplam: number;
  sayfayaGit: (sayfa: number) => void;
}

function Sayfalama({ sayfa, toplam, sayfayaGit }: SayfalamaProps) {
  const sayfaSayisi = Math.max(1, Math.ceil(toplam / SAYFA_BOYUTU));
  return (
    <div className="pagination">
      <span>
        Toplam {toplam} işlem · Sayfa {sayfa} / {sayfaSayisi}
      </span>
      <div>
        <button
          type="button"
          className="button button-outline"
          disabled={sayfa <= 1}
          onClick={() => sayfayaGit(sayfa - 1)}
        >
          Önceki
        </button>
        <button
          type="button"
          className="button button-outline"
          disabled={sayfa >= sayfaSayisi}
          onClick={() => sayfayaGit(sayfa + 1)}
        >
          Sonraki
        </button>
      </div>
    </div>
  );
}
