import { useState, type FormEvent } from 'react';
import { hesapEkle, hesapGuncelle, hesaplariGetir, hesapSil } from '../api/butce.ts';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { Yukleniyor } from '../bilesenler/Yukleniyor.tsx';
import { useOturum } from '../hooks/useOturum.ts';
import { useVeri } from '../hooks/useVeri.ts';
import type { Hesap, HesapTuru } from '../tipler.ts';
import { hataMesaji, kurusaCevir, kurustanMetne, tlBicimle, TUTAR_HATASI } from '../yardimci.ts';

export const HESAP_TURLERI: Record<HesapTuru, string> = {
  banka: 'Banka hesabı',
  nakit: 'Nakit',
  kredi: 'Kredi kartı',
};

const BOS_FORM = { ad: '', tur: 'banka' as HesapTuru, acilis: '0,00' };

export function HesaplarSayfasi() {
  const { token } = useOturum();
  const [form, setForm] = useState(BOS_FORM);
  const [duzenlenenId, setDuzenlenenId] = useState<number | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [yenilemeSayaci, setYenilemeSayaci] = useState(0);

  const durum = useVeri((signal) => hesaplariGetir(token, signal), [token, yenilemeSayaci]);

  function duzenlemeyeBasla(hesap: Hesap) {
    setDuzenlenenId(hesap.id);
    setForm({ ad: hesap.ad, tur: hesap.tur, acilis: kurustanMetne(hesap.acilisKurus) });
  }

  function formuSifirla() {
    setDuzenlenenId(null);
    setForm(BOS_FORM);
  }

  async function submitEt(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const acilisKurus = kurusaCevir(form.acilis);
    if (acilisKurus === null) {
      setHata(TUTAR_HATASI);
      return;
    }
    setHata(null);
    setGonderiliyor(true);
    try {
      const girdi = { ad: form.ad.trim(), tur: form.tur, acilisKurus };
      if (duzenlenenId === null) {
        await hesapEkle(token, girdi);
      } else {
        await hesapGuncelle(token, duzenlenenId, girdi);
      }
      formuSifirla();
      setYenilemeSayaci((onceki) => onceki + 1);
    } catch (e) {
      setHata(hataMesaji(e));
    } finally {
      setGonderiliyor(false);
    }
  }

  async function sil(hesap: Hesap) {
    if (!window.confirm(`“${hesap.ad}” hesabı ve bağlı işlemleri silinsin mi?`)) return;
    try {
      await hesapSil(token, hesap.id);
      if (duzenlenenId === hesap.id) formuSifirla();
      setYenilemeSayaci((onceki) => onceki + 1);
    } catch (e) {
      setHata(hataMesaji(e));
    }
  }

  return (
    <div>
      <div className="page-heading">
        <div>
          <h1>Hesaplar</h1>
          <p>Paran nerede duruyor? Bakiye, açılış tutarına işlemlerin eklenmesiyle bulunur.</p>
        </div>
        {durum.tur === 'basarili' && <span className="soft-chip">{durum.veri.length} hesap</span>}
      </div>
      {hata && <HataMesaji mesaj={hata} />}
      <div className="account-layout">
        <section className="panel">
          <div className="panel-heading">
            <h2>Açık hesaplar</h2>
          </div>
          {durum.tur === 'yukleniyor' && <Yukleniyor />}
          {durum.tur === 'hata' && <HataMesaji mesaj={durum.mesaj} />}
          {durum.tur === 'basarili' && durum.veri.length === 0 && (
            <div className="empty-state compact">
              <h3>Henüz hesabın yok</h3>
              <p>Cüzdanındaki nakitle başlayabilirsin.</p>
            </div>
          )}
          {durum.tur === 'basarili' && (
            <div>
              {durum.veri.map((hesap) => (
                <article className="managed-account" key={hesap.id}>
                  <div className="managed-account-main">
                    <b>{hesap.ad}</b>
                    <small>{HESAP_TURLERI[hesap.tur]}</small>
                    <span className="balance">{tlBicimle(hesap.bakiyeKurus)}</span>
                  </div>
                  <div className="row-actions">
                    <button
                      type="button"
                      className="text-link"
                      onClick={() => duzenlemeyeBasla(hesap)}
                    >
                      Düzenle
                    </button>
                    <button type="button" className="link-danger" onClick={() => sil(hesap)}>
                      Sil
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>
        <section className="panel">
          <div className="panel-heading">
            <h2>{duzenlenenId === null ? 'Yeni hesap' : 'Hesabı düzenle'}</h2>
          </div>
          <form onSubmit={submitEt} className="stack-form">
            <label>
              Hesap adı
              <input
                required
                maxLength={80}
                placeholder="Örn. Günlük banka hesabı"
                value={form.ad}
                onChange={(e) => setForm({ ...form, ad: e.target.value })}
              />
            </label>
            <label>
              Hesap türü
              <select
                value={form.tur}
                onChange={(e) => setForm({ ...form, tur: e.target.value as HesapTuru })}
              >
                <option value="banka">Banka</option>
                <option value="nakit">Nakit</option>
                <option value="kredi">Kredi</option>
              </select>
            </label>
            <label>
              Açılış bakiyesi
              <div className="money-input">
                <input
                  required
                  inputMode="decimal"
                  value={form.acilis}
                  onChange={(e) => setForm({ ...form, acilis: e.target.value })}
                />
                <span>TRY</span>
              </div>
              <small>Bugün hesapta olan tutar. Örnek: 1250,50</small>
            </label>
            <div className="form-actions">
              {duzenlenenId !== null && (
                <button type="button" className="button button-outline" onClick={formuSifirla}>
                  İptal
                </button>
              )}
              <button disabled={gonderiliyor} className="button button-dark">
                {gonderiliyor ? 'Kaydediliyor…' : duzenlenenId === null ? 'Hesabı aç' : 'Kaydet'}
              </button>
            </div>
          </form>
        </section>
      </div>
    </div>
  );
}
