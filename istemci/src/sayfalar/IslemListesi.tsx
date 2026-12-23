import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import { apiDelete } from '../api/istemci.ts';
import { hesaplariGetir, islemleriGetir, kategorileriGetir } from '../api/butce.ts';
import type { Hesap, Islem, IslemTuru, Kategori } from '../tipler.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { apiMesaji, tarihTR, tlBicimle } from '../yardimci.ts';
import { handleUnauthorizedResponse, TABAN_URL } from '../api/istemci.ts';

export function IslemListesi() {
  const { token } = useOturum();
  const [params, setParams] = useSearchParams();
  const [rows, setRows] = useState<Islem[]>([]);
  const [accounts, setAccounts] = useState<Hesap[]>([]);
  const [categories, setCategories] = useState<Kategori[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [csvNotice, setCsvNotice] = useState('');
  const fileInput = useRef<HTMLInputElement>(null);
  const page = Number(params.get('sayfa') || 1);
  const size = 12;
  const load = useCallback(() => {
    if (!token) return;
    setLoading(true); setError('');
    Promise.all([islemleriGetir(token, { baslangic: params.get('baslangic') || undefined,
      bitis: params.get('bitis') || undefined, hesapId: params.has('hesapId') ? Number(params.get('hesapId')) : undefined,
      kategoriId: params.has('kategoriId') ? Number(params.get('kategoriId')) : undefined,
      tur: (params.get('tur') || undefined) as IslemTuru | undefined, sayfa: page, boyut: size }),
      hesaplariGetir(token), kategorileriGetir(token)])
      .then(([items, accountRows, categoryRows]) => { setRows(items); setAccounts(accountRows); setCategories(categoryRows); })
      .catch(err => setError(apiMesaji(err)))
      .finally(() => setLoading(false));
  }, [token, params, page]);
  useEffect(() => { load(); }, [load]);

  function update(key: string, value: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value); else next.delete(key);
    next.delete('sayfa'); setParams(next);
  }
  async function remove(item: Islem) {
    if (!token || !window.confirm(`${item.kategoriAdi} işlemi silinsin mi?`)) return;
    try { await apiDelete(`/islemler/${item.id}`, { token }); load(); }
    catch (err) { setError(apiMesaji(err)); }
  }
  async function exportCsv() {
    if (!token) return;
    try {
      const response = await fetch(`${TABAN_URL}/islemler/csv/disari-aktar`, { headers: { Authorization: `Bearer ${token}` } });
      handleUnauthorizedResponse(response, true);
      if (!response.ok) throw new Error('CSV dışa aktarılamadı. Oturumunu kontrol et.');
      const url = URL.createObjectURL(await response.blob());
      const anchor = document.createElement('a'); anchor.href = url; anchor.download = 'butce-islemleri.csv'; anchor.click();
      URL.revokeObjectURL(url); setCsvNotice('CSV dosyası indirildi.');
    } catch (err) { setError(err instanceof Error ? err.message : 'CSV dışa aktarılamadı.'); }
  }
  async function importCsv(file?: File) {
    if (!token || !file) return;
    const form = new FormData(); form.append('file', file);
    try {
      const response = await fetch(`${TABAN_URL}/islemler/csv/ice-aktar`, { method: 'POST', headers: { Authorization: `Bearer ${token}` }, body: form });
      handleUnauthorizedResponse(response, true);
      const result = await response.json();
      if (!response.ok) throw new Error(Array.isArray(result.detail) ? result.detail.join(' · ') : result.detail || 'CSV içe aktarılamadı.');
      setCsvNotice(`${result.aktarilanIslemSayisi} işlem içe aktarıldı.`); load();
    } catch (err) { setError(err instanceof Error ? err.message : 'CSV içe aktarılamadı.'); }
    finally { if (fileInput.current) fileInput.current.value = ''; }
  }
  return <div className="page-wrap">
    <div className="page-heading"><div><span className="eyebrow">GELİR VE GİDERLER</span><h1>İşlemler</h1><p>Hareketlerini filtrele, düzenle ve kontrol et.</p></div><div className="row-actions"><input ref={fileInput} type="file" accept=".csv,text/csv" hidden onChange={event => importCsv(event.target.files?.[0])} /><button className="button button-outline" onClick={() => fileInput.current?.click()}>CSV içe aktar</button><button className="button button-outline" onClick={exportCsv}>CSV indir</button><Link to="/islemler/yeni" className="button button-dark">＋ İşlem ekle</Link></div></div>
    {csvNotice && <div className="notice notice-success">{csvNotice}</div>}
    <section className="panel filter-panel"><div className="filter-grid">
      <label>Başlangıç<input type="date" value={params.get('baslangic') || ''} onChange={e => update('baslangic', e.target.value)} /></label>
      <label>Bitiş<input type="date" value={params.get('bitis') || ''} onChange={e => update('bitis', e.target.value)} /></label>
      <label>Hesap<select value={params.get('hesapId') || ''} onChange={e => update('hesapId', e.target.value)}><option value="">Tüm hesaplar</option>{accounts.map(row => <option value={row.id} key={row.id}>{row.ad}</option>)}</select></label>
      <label>Kategori<select value={params.get('kategoriId') || ''} onChange={e => update('kategoriId', e.target.value)}><option value="">Tüm kategoriler</option>{categories.map(row => <option value={row.id} key={row.id}>{row.ad}</option>)}</select></label>
      <label>Tür<select value={params.get('tur') || ''} onChange={e => update('tur', e.target.value)}><option value="">Gelir ve gider</option><option value="gelir">Gelir</option><option value="gider">Gider</option></select></label>
      <button className="button button-quiet clear-filters" onClick={() => setParams({})}>Filtreleri temizle</button>
    </div></section>
    {error && <div className="notice notice-error" role="alert">{error}</div>}
    <section className="panel transaction-panel"><div className="panel-heading"><div><span className="eyebrow">HESAP HAREKETLERİ</span><h2>İşlem geçmişi</h2></div><span className="subtle">Sayfa {page}</span></div>
      {loading ? <div className="skeleton" /> : rows.length === 0 ? <div className="empty-state"><span className="empty-illustration">↕</span><h3>Bu filtrelerde işlem bulunamadı</h3><p>Filtreleri değiştir veya yeni bir gelir/gider kaydı ekle.</p></div> : <>
        <div className="table-wrap"><table><thead><tr><th>Tarih</th><th>İşlem</th><th>Hesap</th><th>Tutar</th><th></th></tr></thead><tbody>{rows.map(row => <tr key={row.id}><td>{tarihTR(row.tarih)}</td><td><span className={`type-dot ${row.tur}`} /><span className="transaction-title">{row.aciklama || row.kategoriAdi}<small>{row.kategoriAdi}</small></span></td><td>{row.hesapAdi}</td><td className={`amount ${row.tur}`}>{row.tur === 'gelir' ? '+' : '−'}{tlBicimle(row.tutarKurus)}</td><td className="row-actions"><Link to={`/islemler/${row.id}`} className="text-link">Düzenle</Link><button className="link-danger" onClick={() => remove(row)}>Sil</button></td></tr>)}</tbody></table></div>
        <div className="pagination"><span>Gösterilen {rows.length} işlem</span><div><button className="button button-outline" disabled={page <= 1} onClick={() => update('sayfa', String(page - 1))}>← Önceki</button><button className="button button-outline" disabled={rows.length < size} onClick={() => update('sayfa', String(page + 1))}>Sonraki →</button></div></div>
      </>}
    </section>
  </div>;
}
