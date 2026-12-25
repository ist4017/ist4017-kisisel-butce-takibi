import { Link, useSearchParams } from 'react-router';
import { aylikRaporGetir, hesaplariGetir } from '../api/butce.ts';
import { ButceCubugu } from '../bilesenler/ButceCubugu.tsx';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { useOturum } from '../hooks/useOturum.ts';
import { useVeri } from '../hooks/useVeri.ts';
import type { AylikKategori, AylikRapor, Hesap } from '../tipler.ts';
import { dolulukSinifi, gecerliAy, tlBicimle } from '../yardimci.ts';
import { HESAP_TURLERI } from './HesaplarSayfasi.tsx';

export function GenelBakis() {
  const { token, kullanici } = useOturum();
  const [parametreler, setParametreler] = useSearchParams();
  const ay = gecerliAy(parametreler.get('ay')); // ay adreste durur: /?ay=2026-12

  const durum = useVeri(
    (signal) => Promise.all([aylikRaporGetir(token, ay, signal), hesaplariGetir(token, signal)]),
    [token, ay],
  );

  return (
    <div>
      <div className="page-heading">
        <div>
          <h1>Ayın özeti</h1>
          <p>Merhaba {kullanici?.kullaniciAdi}, bu ay ne girdi, ne çıktı, ne kaldı?</p>
        </div>
        <div className="row-actions">
          <label className="month-picker">
            <span>Ay</span>
            <input
              type="month"
              value={ay}
              onChange={(e) => setParametreler({ ay: e.target.value })}
            />
          </label>
          <Link to="/islemler/yeni" className="button button-dark">
            İşlem ekle
          </Link>
        </div>
      </div>

      {durum.tur === 'yukleniyor' && <Yukleniyor />}
      {durum.tur === 'hata' && <HataMesaji mesaj={durum.mesaj} />}
      {durum.tur === 'basarili' && (
        <>
          <AySonucu rapor={durum.veri[0]} />
          <div className="dashboard-grid">
            <ButcePaneli kategoriler={durum.veri[0].kategoriler} />
            <HesapPaneli hesaplar={durum.veri[1]} />
          </div>
        </>
      )}
    </div>
  );
}

// Defterdeki alt toplam gibi okunur: gelir − gider = net.
function AySonucu({ rapor }: { rapor: AylikRapor }) {
  return (
    <section className="ledger">
      <div>
        <span>Toplam gelir</span>
        <strong>{tlBicimle(rapor.toplamGelirKurus)}</strong>
      </div>
      <div className="ledger-minus">
        <span>Toplam gider</span>
        <strong>{tlBicimle(rapor.toplamGiderKurus)}</strong>
      </div>
      <div className={`ledger-net ${rapor.netKurus < 0 ? 'negative' : ''}`}>
        <span>Net</span>
        <strong>{tlBicimle(rapor.netKurus)}</strong>
      </div>
    </section>
  );
}

function ButcePaneli({ kategoriler }: { kategoriler: AylikKategori[] }) {
  return (
    <section className="panel">
      <div className="panel-heading">
        <h2>Kategorilere göre harcama</h2>
        <Link to="/butceler" className="text-link">
          Bütçeleri düzenle
        </Link>
      </div>
      {kategoriler.length === 0 ? (
        <div className="empty-state">
          <h3>Bu ay hareket yok</h3>
          <p>Bir gider eklediğinde kategorisi burada görünür.</p>
          <Link to="/islemler/yeni" className="button button-outline">
            İşlem ekle
          </Link>
        </div>
      ) : (
        <div className="budget-list">
          {kategoriler.map((kategori) => (
            <div className="budget-row" key={kategori.kategoriId}>
              <div className="budget-row-top">
                <div>
                  <b>{kategori.kategoriAdi}</b>
                  <small>
                    {tlBicimle(kategori.harcananKurus)}
                    {kategori.butceKurus === null
                      ? ' harcandı · bütçe belirlenmedi'
                      : ` / ${tlBicimle(kategori.butceKurus)}`}
                  </small>
                </div>
                {kategori.butceKurus !== null && (
                  <span className={`percent ${dolulukSinifi(kategori.yuzde)}`}>
                    %{kategori.yuzde}
                  </span>
                )}
              </div>
              {kategori.butceKurus !== null && <ButceCubugu yuzde={kategori.yuzde} />}
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

function HesapPaneli({ hesaplar }: { hesaplar: Hesap[] }) {
  return (
    <section className="panel">
      <div className="panel-heading">
        <h2>Hesaplardaki para</h2>
        <Link to="/hesaplar" className="text-link">
          Hesapları düzenle
        </Link>
      </div>
      {hesaplar.length === 0 ? (
        <div className="empty-state compact">
          <p>İşlem yazabilmek için önce bir hesap aç.</p>
          <Link to="/hesaplar" className="text-link">
            Hesap aç
          </Link>
        </div>
      ) : (
        <div>
          {hesaplar.map((hesap) => (
            <div className="account-row" key={hesap.id}>
              <div>
                <b>{hesap.ad}</b>
                <small>{HESAP_TURLERI[hesap.tur]}</small>
              </div>
              <strong>{tlBicimle(hesap.bakiyeKurus)}</strong>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
