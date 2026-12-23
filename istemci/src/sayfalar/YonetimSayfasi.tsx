import { useEffect, useState, type FormEvent } from 'react';
import { varsayilanKategoriEkle, varsayilanKategorileriGetir, varsayilanKategoriGuncelle, yonetimOzetiGetir } from '../api/butce.ts';
import type { IslemTuru, Kategori, YonetimOzeti } from '../tipler.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { apiMesaji } from '../yardimci.ts';

export function YonetimSayfasi() {
  const { token } = useOturum();
  const [summary, setSummary] = useState<YonetimOzeti | null>(null);
  const [categories, setCategories] = useState<Kategori[]>([]);
  const [name, setName] = useState('');
  const [kind, setKind] = useState<IslemTuru>('gider');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  async function load() {
    if (!token) return;
    setLoading(true);
    try { const [counts, rows] = await Promise.all([yonetimOzetiGetir(token), varsayilanKategorileriGetir(token)]); setSummary(counts); setCategories(rows); setError(''); }
    catch (err) { setError(apiMesaji(err)); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load(); }, [token]);

  async function submit(event: FormEvent) {
    event.preventDefault(); if (!token) return;
    try { await varsayilanKategoriEkle(token, { ad: name.trim(), tur: kind }); setName(''); await load(); }
    catch (err) { setError(apiMesaji(err)); }
  }
  async function rename(item: Kategori) {
    if (!token) return;
    const ad = window.prompt('Kategori adı', item.ad)?.trim();
    if (!ad || ad === item.ad) return;
    try { await varsayilanKategoriGuncelle(token, item.id, { ad, tur: item.tur }); await load(); }
    catch (err) { setError(apiMesaji(err)); }
  }

  return <div className="page-wrap"><div className="page-heading"><div><span className="eyebrow">YÖNETİM ALANI</span><h1>Yönetici özeti</h1><p>Genel kullanım sayılarını ve ortak kategori listesini yönet.</p></div><span className="privacy-chip">◉ Gizlilik korumalı görünüm</span></div>
    {error && <div className="notice notice-error" role="alert">{error}</div>}
    {loading ? <div className="skeleton large-skeleton" /> : summary && <>
      <div className="privacy-note"><span>◉</span><div><b>Finansal kayıtlar görünmez</b><p>Bu panel kişi adı, hesap adı veya işlem satırı göstermez; yalnızca toplu kayıt adetlerini sunar.</p></div></div>
      <div className="metric-grid admin-metrics"><Metric label="Kayıtlı kullanıcı" value={summary.kullaniciSayisi} icon="♙" /><Metric label="Hesap kaydı" value={summary.hesapSayisi} icon="▤" /><Metric label="İşlem kaydı" value={summary.islemSayisi} icon="↕" /></div>
      <div className="admin-grid"><section className="panel"><div className="panel-heading"><div><span className="eyebrow">PAYLAŞILAN SÖZLÜK</span><h2>Varsayılan kategoriler</h2></div></div><div className="category-admin-list">{categories.map(item => <article key={item.id}><span className={`type-dot ${item.tur}`} /><span>{item.ad}</span><span className="soft-chip">{item.tur === 'gelir' ? 'Gelir' : 'Gider'}</span><button className="text-link" onClick={() => rename(item)}>Düzenle</button></article>)}</div></section>
        <section className="panel form-panel"><div className="panel-heading"><div><span className="eyebrow">YENİ PAYLAŞILAN ALAN</span><h2>Kategori ekle</h2></div></div><form onSubmit={submit} className="stack-form"><label>Kategori adı<input required maxLength={80} value={name} onChange={e => setName(e.target.value)} placeholder="Örn. Sağlık" /></label><label>Tür<select value={kind} onChange={e => setKind(e.target.value as IslemTuru)}><option value="gider">Gider</option><option value="gelir">Gelir</option></select></label><button className="button button-dark">Varsayılan kategori ekle</button></form></section></div>
    </>}
  </div>;
}

function Metric({ label, value, icon }: { label: string; value: number; icon: string }) {
  return <article className="metric-card metric-neutral"><div className="metric-top"><span>{label}</span><span className="metric-icon">{icon}</span></div><strong>{value.toLocaleString('tr-TR')}</strong><small>Toplu ve anonim sayı</small></article>;
}
