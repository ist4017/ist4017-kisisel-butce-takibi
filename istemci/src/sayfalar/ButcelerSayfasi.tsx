import { useEffect, useMemo, useState, type FormEvent } from 'react';
import { useSearchParams } from 'react-router';
import { butceEkle, butceleriGetir, kategorileriGetir } from '../api/butce.ts';
import type { Butce, Kategori } from '../tipler.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { apiMesaji, buAy, tlBicimle, tlMetnindenKurusa } from '../yardimci.ts';

export function ButcelerSayfasi() {
  const { token } = useOturum();
  const [params, setParams] = useSearchParams();
  const monthParam = params.get('ay');
  const month = monthParam && /^\d{4}-(0[1-9]|1[0-2])$/.test(monthParam) ? monthParam : buAy();
  const [budgets, setBudgets] = useState<Butce[]>([]);
  const [categories, setCategories] = useState<Kategori[]>([]);
  const [categoryId, setCategoryId] = useState('');
  const [limit, setLimit] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  async function load() {
    if (!token) return;
    setLoading(true); setError('');
    try {
      const [budgetRows, categoryRows] = await Promise.all([butceleriGetir(token, month), kategorileriGetir(token)]);
      setBudgets(budgetRows); setCategories(categoryRows.filter(item => item.tur === 'gider'));
    } catch (err) { setError(apiMesaji(err)); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load(); }, [token, month]);
  const available = useMemo(() => categories.filter(item => !budgets.some(budget => budget.kategoriId === item.id)), [categories, budgets]);
  const selectedCategoryId = available.some(item => String(item.id) === categoryId)
    ? categoryId
    : String(available[0]?.id ?? '');
  useEffect(() => {
    if (selectedCategoryId !== categoryId) setCategoryId(selectedCategoryId);
  }, [selectedCategoryId, categoryId]);
  useEffect(() => {
    if (monthParam !== month) {
      const next = new URLSearchParams(params);
      next.set('ay', month);
      setParams(next, { replace: true });
    }
  }, [month, monthParam, params, setParams]);

  async function submit(event: FormEvent) {
    event.preventDefault(); if (!token) return;
    setSaving(true); setError('');
    try {
      if (!selectedCategoryId) return;
      await butceEkle(token, { kategoriId: Number(selectedCategoryId), ay: month, sinirKurus: tlMetnindenKurusa(limit) });
      setLimit(''); await load();
    } catch (err) { setError(apiMesaji(err)); }
    finally { setSaving(false); }
  }

  return <div className="page-wrap"><div className="page-heading"><div><span className="eyebrow">HEDEFLER VE KONTROL</span><h1>Aylık bütçeler</h1><p>Gider kategorilerine limit koy, ay ilerledikçe harcamalarını izle.</p></div><label className="month-picker"><span>Bütçe ayı</span><input type="month" value={month} onChange={e => { const next = new URLSearchParams(params); next.set('ay', e.target.value); setParams(next); }} /></label></div>
    {error && <div className="notice notice-error" role="alert">{error}</div>}
    <div className="budget-layout"><section className="panel"><div className="panel-heading"><div><span className="eyebrow">{month}</span><h2>Kategori limitleri</h2></div><span className="soft-chip">{budgets.length} bütçe</span></div>
      {loading ? <div className="skeleton" /> : budgets.length === 0 ? <div className="empty-state"><span className="empty-illustration">◷</span><h3>Bu ay için bütçe yok</h3><p>Bir kategori seçip limit belirleyerek planına başlayabilirsin.</p></div> : <div className="budget-list budget-list-large">{budgets.map(item => <BudgetRow key={item.id} item={item} />)}</div>}
    </section><section className="panel form-panel budget-form-panel"><div className="panel-heading"><div><span className="eyebrow">HARCAMA HEDEFİ</span><h2>Limit belirle</h2></div></div>
      {available.length === 0 ? <div className="empty-state compact"><p>Tüm gider kategorileri için bu ay zaten bir limit belirlendi.</p></div> : <form onSubmit={submit} className="stack-form"><label>Gider kategorisi<select required value={selectedCategoryId} onChange={e => setCategoryId(e.target.value)}>{available.map(item => <option key={item.id} value={item.id}>{item.ad}</option>)}</select></label><label>Aylık limit<div className="money-input"><input required inputMode="decimal" placeholder="0,00" value={limit} onChange={e => setLimit(e.target.value)} /><span>TRY</span></div><small>Örnek: 2500,00</small></label><button disabled={saving || !selectedCategoryId} className="button button-dark">{saving ? 'Kaydediliyor…' : 'Bütçeyi kaydet'}</button></form>}
      <div className="budget-legend"><span><i className="legend-dot green" />%80 altı</span><span><i className="legend-dot orange" />%80–100</span><span><i className="legend-dot red" />%100 üzeri</span></div>
    </section></div>
  </div>;
}

function BudgetRow({ item }: { item: Butce }) {
  const pct = item.yuzde;
  const tone = pct >= 100 ? 'danger' : pct >= 80 ? 'warning' : '';
  return <article className="budget-row"><div className="budget-row-top"><div><b>{item.kategoriAdi}</b><small>{tlBicimle(item.harcananKurus)} harcandı · {tlBicimle(item.sinirKurus)} limit</small></div><span className={`percent ${tone}`}>%{pct}</span></div><div className="progress-track"><div className={`progress-fill ${tone}`} style={{ width: `${Math.min(pct, 100)}%` }} /></div><small className="budget-hint">{pct >= 100 ? `Limit ${tlBicimle(item.harcananKurus - item.sinirKurus)} aşıldı` : `${tlBicimle(item.sinirKurus - item.harcananKurus)} kullanılabilir`}</small></article>;
}
