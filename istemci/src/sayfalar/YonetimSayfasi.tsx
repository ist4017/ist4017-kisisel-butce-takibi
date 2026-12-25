import { useState } from 'react';
import {
  varsayilanKategoriEkle,
  varsayilanKategoriGuncelle,
  varsayilanKategorileriGetir,
  yonetimOzetiGetir,
} from '../api/butce.ts';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { KategoriFormu } from '../bilesenler/KategoriFormu.tsx';
import { KategoriListesi } from '../bilesenler/KategoriListesi.tsx';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { useOturum } from '../hooks/useOturum.ts';
import { useVeri } from '../hooks/useVeri.ts';
import type { Kategori, KategoriGirdisi } from '../tipler.ts';
import { hataMesaji } from '../yardimci.ts';

export function YonetimSayfasi() {
  const { token } = useOturum();
  const [hata, setHata] = useState<string | null>(null);
  const [yenilemeSayaci, setYenilemeSayaci] = useState(0);

  const durum = useVeri(
    (signal) =>
      Promise.all([yonetimOzetiGetir(token, signal), varsayilanKategorileriGetir(token, signal)]),
    [token, yenilemeSayaci],
  );

  async function kaydet(girdi: KategoriGirdisi) {
    await varsayilanKategoriEkle(token, girdi);
    setYenilemeSayaci((onceki) => onceki + 1);
  }

  async function yenidenAdlandir(kategori: Kategori) {
    const ad = window.prompt('Kategori adı', kategori.ad)?.trim();
    if (!ad || ad === kategori.ad) return;
    setHata(null);
    try {
      await varsayilanKategoriGuncelle(token, kategori.id, { ad, tur: kategori.tur });
      setYenilemeSayaci((onceki) => onceki + 1);
    } catch (e) {
      setHata(hataMesaji(e));
    }
  }

  return (
    <div>
      <div className="page-heading">
        <div>
          <h1>Yönetim</h1>
          <p>Yalnız toplam sayıları görürsün. Kimin ne harcadığı yöneticiye de kapalıdır.</p>
        </div>
      </div>
      {hata && <HataMesaji mesaj={hata} />}
      {durum.tur === 'yukleniyor' && <Yukleniyor />}
      {durum.tur === 'hata' && <HataMesaji mesaj={durum.mesaj} />}
      {durum.tur === 'basarili' && (
        <>
          <section className="ledger">
            <SayiKutusu ad="Kayıtlı kullanıcı" sayi={durum.veri[0].kullaniciSayisi} />
            <SayiKutusu ad="Hesap kaydı" sayi={durum.veri[0].hesapSayisi} />
            <SayiKutusu ad="İşlem kaydı" sayi={durum.veri[0].islemSayisi} />
          </section>
          <div className="admin-grid">
            <section className="panel">
              <div className="panel-heading">
                <h2>Hazır kategoriler</h2>
              </div>
              <KategoriListesi kategoriler={durum.veri[1]} duzenle={yenidenAdlandir} />
            </section>
            <section className="panel">
              <div className="panel-heading">
                <h2>Yeni hazır kategori</h2>
              </div>
              <KategoriFormu dugmeMetni="Herkes için ekle" kaydet={kaydet} />
            </section>
          </div>
        </>
      )}
    </div>
  );
}

function SayiKutusu({ ad, sayi }: { ad: string; sayi: number }) {
  return (
    <div>
      <span>{ad}</span>
      <strong>{sayi.toLocaleString('tr-TR')}</strong>
    </div>
  );
}
