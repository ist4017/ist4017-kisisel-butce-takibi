import { useState, type FormEvent } from 'react';
import { useSearchParams } from 'react-router';
import { butceEkle, butceleriGetir, kategorileriGetir } from '../api/butce.ts';
import { ButceCubugu } from '../bilesenler/ButceCubugu.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { useOturum } from '../hooks/useOturum.ts';
import { useVeri } from '../hooks/useVeri.ts';
import type { Butce, Kategori } from '../tipler.ts';
import {
  dolulukSinifi,
  gecerliAy,
  hataMesaji,
  kurusaCevir,
  tlBicimle,
  TUTAR_HATASI,
} from '../yardimci.ts';

export function ButcelerSayfasi() {
  const { token } = useOturum();
  const [parametreler, setParametreler] = useSearchParams();
  const ay = gecerliAy(parametreler.get('ay'));
  const [yenilemeSayaci, setYenilemeSayaci] = useState(0);

  const durum = useVeri(
    (signal) => Promise.all([butceleriGetir(token, ay, signal), kategorileriGetir(token, signal)]),
    [token, ay, yenilemeSayaci],
  );

  return (
    <div>
      <div className="page-heading">
        <div>
          <h1>Aylık bütçeler</h1>
          <p>Bir kategoriye aylık sınır koy; çizgi %80 işaretini geçince renk değişir.</p>
        </div>
        <label className="month-picker">
          <span>Ay</span>
          <input
            type="month"
            value={ay}
            onChange={(e) => setParametreler({ ay: e.target.value })}
          />
        </label>
      </div>
      {durum.tur === 'yukleniyor' && <Yukleniyor />}
      {durum.tur === 'hata' && <HataMesaji mesaj={durum.mesaj} />}
      {durum.tur === 'basarili' && (
        <div className="budget-layout">
          <ButceListesi butceler={durum.veri[0]} />
          <ButceFormu
            ay={ay}
            // Bu ay bütçesi olan kategoriler seçenekler arasında gösterilmez.
            kategoriler={durum.veri[1].filter(
              (kategori) =>
                kategori.tur === 'gider' &&
                !durum.veri[0].some((butce) => butce.kategoriId === kategori.id),
            )}
            eklendi={() => setYenilemeSayaci((onceki) => onceki + 1)}
          />
        </div>
      )}
    </div>
  );
}

function ButceListesi({ butceler }: { butceler: Butce[] }) {
  return (
    <section className="panel">
      <div className="panel-heading">
        <h2>Kategori sınırları</h2>
        <span className="soft-chip">{butceler.length} bütçe</span>
      </div>
      {butceler.length === 0 ? (
        <div className="empty-state">
          <h3>Bu ay için bütçe yok</h3>
          <p>En çok harcadığın kategoriyle başla.</p>
        </div>
      ) : (
        <div className="budget-list">
          {butceler.map((butce) => {
            const kalan = butce.sinirKurus - butce.harcananKurus;
            return (
              <article className="budget-row" key={butce.id}>
                <div className="budget-row-top">
                  <div>
                    <b>{butce.kategoriAdi}</b>
                    <small>
                      {tlBicimle(butce.harcananKurus)} harcandı · {tlBicimle(butce.sinirKurus)}{' '}
                      sınır
                    </small>
                  </div>
                  <span className={`percent ${dolulukSinifi(butce.yuzde)}`}>%{butce.yuzde}</span>
                </div>
                <ButceCubugu yuzde={butce.yuzde} />
                <small>
                  {kalan >= 0 ? `${tlBicimle(kalan)} kaldı` : `Sınır ${tlBicimle(-kalan)} aşıldı`}
                </small>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}

interface ButceFormuProps {
  ay: string;
  kategoriler: Kategori[];
  eklendi: () => void;
}

function ButceFormu({ ay, kategoriler, eklendi }: ButceFormuProps) {
  const { token } = useOturum();
  const [kategoriId, setKategoriId] = useState(kategoriler[0]?.id);
  const [sinir, setSinir] = useState('');
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);

  async function submitEt(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const sinirKurus = kurusaCevir(sinir);
    if (!sinirKurus) {
      setHata(TUTAR_HATASI);
      return;
    }
    setHata(null);
    setGonderiliyor(true);
    try {
      await butceEkle(token, { kategoriId, ay, sinirKurus });
      eklendi();
    } catch (e) {
      setHata(hataMesaji(e));
      setGonderiliyor(false);
    }
  }

  return (
    <section className="panel">
      <div className="panel-heading">
        <h2>Yeni sınır</h2>
      </div>
      {kategoriler.length === 0 ? (
        <div className="empty-state compact">
          <p>Bütün gider kategorilerinin bu ay sınırı var.</p>
        </div>
      ) : (
        <form onSubmit={submitEt} className="stack-form">
          <label>
            Gider kategorisi
            <select value={kategoriId} onChange={(e) => setKategoriId(Number(e.target.value))}>
              {kategoriler.map((kategori) => (
                <option key={kategori.id} value={kategori.id}>
                  {kategori.ad}
                </option>
              ))}
            </select>
          </label>
          <label>
            Aylık sınır
            <div className="money-input">
              <input
                required
                inputMode="decimal"
                placeholder="0,00"
                value={sinir}
                onChange={(e) => setSinir(e.target.value)}
              />
              <span>TRY</span>
            </div>
            <small>Örnek: 2500,00</small>
          </label>
          {hata && <HataMesaji mesaj={hata} />}
          <button disabled={gonderiliyor} className="button button-dark">
            {gonderiliyor ? 'Kaydediliyor…' : 'Bütçeyi kaydet'}
          </button>
        </form>
      )}
      <div className="budget-legend">
        <span>
          <i className="legend-dot green" />
          %80 altı
        </span>
        <span>
          <i className="legend-dot orange" />
          %80–99
        </span>
        <span>
          <i className="legend-dot red" />
          %100 ve üzeri
        </span>
      </div>
    </section>
  );
}
