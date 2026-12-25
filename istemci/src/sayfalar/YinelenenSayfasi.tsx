import { useState, type FormEvent } from 'react';
import { Link } from 'react-router';
import {
  hesaplariGetir,
  kategorileriGetir,
  yinelenenEkle,
  yineleneniDurdur,
  yinelenenleriGetir,
  yinelenenleriUret,
} from '../api/butce.ts';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { useOturum } from '../hooks/useOturum.ts';
import { useVeri } from '../hooks/useVeri.ts';
import type { Hesap, Kategori, YinelenenIslem } from '../tipler.ts';
import { buAy, hataMesaji, kurusaCevir, tlBicimle, TUTAR_HATASI } from '../yardimci.ts';

export function YinelenenSayfasi() {
  const { token } = useOturum();
  const [hata, setHata] = useState<string | null>(null);
  const [bilgi, setBilgi] = useState<string | null>(null);
  const [yenilemeSayaci, setYenilemeSayaci] = useState(0);

  const durum = useVeri(
    (signal) =>
      Promise.all([
        yinelenenleriGetir(token, signal),
        hesaplariGetir(token, signal),
        kategorileriGetir(token, signal),
      ]),
    [token, yenilemeSayaci],
  );

  async function buAyiUret() {
    setHata(null);
    setBilgi(null);
    try {
      const sonuc = await yinelenenleriUret(token, buAy());
      setBilgi(`${sonuc.ay} için ${sonuc.olusturulanIslemSayisi} işlem oluşturuldu.`);
    } catch (e) {
      setHata(hataMesaji(e));
    }
  }

  async function durdur(plan: YinelenenIslem) {
    const onay = window.confirm(
      `${plan.kategoriAdi} planı durdurulsun mu? Geçmiş işlemler korunur.`,
    );
    if (!onay) return;
    setHata(null);
    try {
      await yineleneniDurdur(token, plan.id);
      setBilgi('Tekrarlama planı durduruldu.');
      setYenilemeSayaci((onceki) => onceki + 1);
    } catch (e) {
      setHata(hataMesaji(e));
    }
  }

  function planEklendi() {
    setBilgi('Aylık gider planı eklendi.');
    setYenilemeSayaci((onceki) => onceki + 1);
  }

  return (
    <div>
      <div className="page-heading">
        <div>
          <h1>Tekrarlayan giderler</h1>
          <p>Kira ve abonelikleri bir kez yaz, her ay işlemi kendiliğinden oluşsun.</p>
        </div>
        <button type="button" className="button button-dark" onClick={buAyiUret}>
          Bu ayı şimdi oluştur
        </button>
      </div>
      {bilgi && (
        <div className="notice notice-success" role="status">
          {bilgi}
        </div>
      )}
      {hata && <HataMesaji mesaj={hata} />}
      {durum.tur === 'yukleniyor' && <Yukleniyor />}
      {durum.tur === 'hata' && <HataMesaji mesaj={durum.mesaj} />}
      {durum.tur === 'basarili' && (
        <div className="account-layout">
          <PlanListesi planlar={durum.veri[0]} durdur={durdur} />
          <PlanFormu
            hesaplar={durum.veri[1]}
            giderKategorileri={durum.veri[2].filter((kategori) => kategori.tur === 'gider')}
            eklendi={planEklendi}
          />
        </div>
      )}
    </div>
  );
}

interface PlanListesiProps {
  planlar: YinelenenIslem[];
  durdur: (plan: YinelenenIslem) => void;
}

function PlanListesi({ planlar, durdur }: PlanListesiProps) {
  return (
    <section className="panel">
      <div className="panel-heading">
        <h2>Planlar</h2>
      </div>
      {planlar.length === 0 ? (
        <div className="empty-state compact">
          <h3>Henüz plan yok</h3>
          <p>Kiran ya da telefon faturan iyi bir başlangıç.</p>
        </div>
      ) : (
        <div>
          {planlar.map((plan) => (
            <article className="managed-account" key={plan.id}>
              <span className="day-mark">{plan.gun}</span>
              <div className="managed-account-main">
                <b>{plan.aciklama || plan.kategoriAdi}</b>
                <small>
                  {plan.kategoriAdi}, her ayın {plan.gun}. günü, {plan.hesapAdi}
                </small>
                <span className="balance">
                  {tlBicimle(plan.tutarKurus)} <small>başlangıç {plan.baslangicAyi}</small>
                </span>
              </div>
              {plan.aktif ? (
                <button type="button" className="link-danger" onClick={() => durdur(plan)}>
                  Durdur
                </button>
              ) : (
                <span className="soft-chip">Durduruldu</span>
              )}
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

interface PlanFormuProps {
  hesaplar: Hesap[];
  giderKategorileri: Kategori[];
  eklendi: () => void;
}

function PlanFormu({ hesaplar, giderKategorileri, eklendi }: PlanFormuProps) {
  const { token } = useOturum();
  const [hesapId, setHesapId] = useState(hesaplar[0]?.id);
  const [kategoriId, setKategoriId] = useState(giderKategorileri[0]?.id);
  const [tutar, setTutar] = useState('');
  const [gun, setGun] = useState('1');
  const [baslangicAyi, setBaslangicAyi] = useState(buAy());
  const [aciklama, setAciklama] = useState('');
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);

  async function submitEt(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const tutarKurus = kurusaCevir(tutar);
    if (!tutarKurus) {
      setHata(TUTAR_HATASI);
      return;
    }
    setHata(null);
    setGonderiliyor(true);
    try {
      await yinelenenEkle(token, {
        hesapId,
        kategoriId,
        tutarKurus,
        aciklama: aciklama.trim(),
        gun: Number(gun),
        baslangicAyi,
      });
      eklendi();
    } catch (e) {
      setHata(hataMesaji(e));
      setGonderiliyor(false);
    }
  }

  return (
    <section className="panel">
      <div className="panel-heading">
        <h2>Yeni plan</h2>
      </div>
      {hesaplar.length === 0 ? (
        <div className="empty-state compact">
          <p>Plan eklemek için önce bir hesap gerekir.</p>
          <Link to="/hesaplar" className="text-link">
            Hesap aç
          </Link>
        </div>
      ) : (
        <form className="stack-form" onSubmit={submitEt}>
          <label>
            Hesap
            <select value={hesapId} onChange={(e) => setHesapId(Number(e.target.value))}>
              {hesaplar.map((hesap) => (
                <option key={hesap.id} value={hesap.id}>
                  {hesap.ad}
                </option>
              ))}
            </select>
          </label>
          <label>
            Gider kategorisi
            <select value={kategoriId} onChange={(e) => setKategoriId(Number(e.target.value))}>
              {giderKategorileri.map((kategori) => (
                <option key={kategori.id} value={kategori.id}>
                  {kategori.ad}
                </option>
              ))}
            </select>
          </label>
          <label>
            Tutar
            <div className="money-input">
              <input
                required
                inputMode="decimal"
                placeholder="0,00"
                value={tutar}
                onChange={(e) => setTutar(e.target.value)}
              />
              <span>TRY</span>
            </div>
          </label>
          <div className="form-two-col">
            <label>
              Ayın günü
              <input
                type="number"
                required
                min="1"
                max="31"
                value={gun}
                onChange={(e) => setGun(e.target.value)}
              />
              <small>Kısa aylarda ayın son gününe alınır.</small>
            </label>
            <label>
              İlk ay
              <input
                type="month"
                required
                value={baslangicAyi}
                onChange={(e) => setBaslangicAyi(e.target.value)}
              />
            </label>
          </div>
          <label>
            Açıklama
            <input
              maxLength={240}
              placeholder="Örn. Ev kirası"
              value={aciklama}
              onChange={(e) => setAciklama(e.target.value)}
            />
          </label>
          {hata && <HataMesaji mesaj={hata} />}
          <button className="button button-dark" disabled={gonderiliyor}>
            {gonderiliyor ? 'Kaydediliyor…' : 'Planı kaydet'}
          </button>
        </form>
      )}
    </section>
  );
}
