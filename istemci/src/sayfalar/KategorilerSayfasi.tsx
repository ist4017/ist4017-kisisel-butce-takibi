import { useState } from 'react';
import { kategoriEkle, kategorileriGetir } from '../api/butce.ts';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { KategoriFormu } from '../bilesenler/KategoriFormu.tsx';
import { KategoriListesi } from '../bilesenler/KategoriListesi.tsx';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { useOturum } from '../hooks/useOturum.ts';
import { useVeri } from '../hooks/useVeri.ts';
import type { KategoriGirdisi } from '../tipler.ts';

export function KategorilerSayfasi() {
  const { token } = useOturum();
  const [yenilemeSayaci, setYenilemeSayaci] = useState(0);
  const durum = useVeri((signal) => kategorileriGetir(token, signal), [token, yenilemeSayaci]);
  const kategoriler = durum.tur === 'basarili' ? durum.veri : [];
  const kendiKategorileri = kategoriler.filter((kategori) => !kategori.varsayilan);

  async function kaydet(girdi: KategoriGirdisi) {
    await kategoriEkle(token, girdi);
    setYenilemeSayaci((onceki) => onceki + 1);
  }

  return (
    <div>
      <div className="page-heading">
        <div>
          <h1>Kategoriler</h1>
          <p>Hazır kategorileri herkes kullanır; eklediklerini yalnız sen görürsün.</p>
        </div>
      </div>
      <div className="account-layout">
        <section className="panel">
          {durum.tur === 'yukleniyor' && <Yukleniyor />}
          {durum.tur === 'hata' && <HataMesaji mesaj={durum.mesaj} />}
          {durum.tur === 'basarili' && (
            <>
              <div className="panel-heading">
                <h2>Senin kategorilerin</h2>
              </div>
              {kendiKategorileri.length === 0 && (
                <div className="empty-state compact">
                  <h3>Kendi kategorin yok</h3>
                  <p>Hazır olanlar yetmezse buraya kendi kategorini ekle.</p>
                </div>
              )}
              <KategoriListesi kategoriler={kendiKategorileri} />
              <div className="panel-heading panel-heading-spaced">
                <h2>Hazır kategoriler</h2>
              </div>
              <KategoriListesi
                kategoriler={kategoriler.filter((kategori) => kategori.varsayilan)}
              />
            </>
          )}
        </section>
        <section className="panel">
          <div className="panel-heading">
            <h2>Yeni kategori</h2>
          </div>
          <KategoriFormu dugmeMetni="Kategoriyi ekle" kaydet={kaydet} />
        </section>
      </div>
    </div>
  );
}
