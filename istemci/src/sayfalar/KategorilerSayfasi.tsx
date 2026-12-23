import { useEffect, useState, type FormEvent } from 'react';
import { kategoriEkle, kategorileriGetir } from '../api/butce.ts';
import type { IslemTuru, Kategori } from '../tipler.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { apiMesaji } from '../yardimci.ts';

export function KategorilerSayfasi() {
  const { token } = useOturum();
  const [rows, setRows] = useState<Kategori[]>([]);
  const [ad, setAd] = useState('');
  const [tur, setTur] = useState<IslemTuru>('gider');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  async function load() {
    if (!token) return;
    setLoading(true);
    try { setRows(await kategorileriGetir(token)); setError(''); }
    catch (err) { setError(apiMesaji(err)); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load(); }, [token]);

  const kendi = rows.filter(row => !row.varsayilan);
  const varsayilan = rows.filter(row => row.varsayilan);

  async function submit(event: FormEvent) {
    event.preventDefault(); if (!token) return;
    setSaving(true); setError(''); setNotice('');
    try {
      await kategoriEkle(token, { ad: ad.trim(), tur });
      setAd(''); setNotice('Kategori eklendi.'); await load();
    } catch (err) { setError(apiMesaji(err)); }
    finally { setSaving(false); }
  }

  return <div className="page-wrap">
    <div className="page-heading"><div><span className="eyebrow">SINIFLANDIRMA</span><h1>Kategoriler</h1><p>Kendi gelir ve gider kategorilerini ekle. Varsayılan kategoriler herkese açıktır.</p></div></div>
    {notice && <div className="notice notice-success" role="status">{notice}</div>}
    {error && <div className="notice notice-error" role="alert">{error}</div>}
    <div className="account-layout">
      <section className="panel account-manager">
        <div className="panel-heading"><div><span className="eyebrow">KENDİ KATEGORİLERİN</span><h2>Kategori listesi</h2></div></div>
        {loading ? <div className="skeleton" /> : kendi.length === 0
          ? <div className="empty-state compact"><h3>Henüz kendi kategorin yok</h3><p>Sağdaki formdan ekleyebilirsin.</p></div>
          : <div className="category-admin-list">{kendi.map(item => <article key={item.id}><span className={`type-dot ${item.tur}`} /><span>{item.ad}</span><span className="soft-chip">{item.tur === 'gelir' ? 'Gelir' : 'Gider'}</span></article>)}</div>}
        <div className="panel-heading" style={{ marginTop: 24 }}><div><span className="eyebrow">PAYLAŞILAN</span><h2>Varsayılan kategoriler</h2></div></div>
        {loading ? null : <div className="category-admin-list">{varsayilan.map(item => <article key={item.id}><span className={`type-dot ${item.tur}`} /><span>{item.ad}</span><span className="soft-chip">{item.tur === 'gelir' ? 'Gelir' : 'Gider'}</span></article>)}</div>}
      </section>
      <section className="panel form-panel">
        <div className="panel-heading"><div><span className="eyebrow">YENİ KATEGORİ</span><h2>Kategori ekle</h2></div></div>
        <form onSubmit={submit} className="stack-form">
          <label>Kategori adı<input required maxLength={80} placeholder="Örn. Abonelik" value={ad} onChange={e => setAd(e.target.value)} /></label>
          <label>Tür<select value={tur} onChange={e => setTur(e.target.value as IslemTuru)}><option value="gider">Gider</option><option value="gelir">Gelir</option></select></label>
          <button disabled={saving} className="button button-dark">{saving ? 'Ekleniyor…' : 'Kategoriyi ekle'}</button>
        </form>
      </section>
    </div>
  </div>;
}
