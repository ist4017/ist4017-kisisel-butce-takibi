import { useEffect, useState, type FormEvent } from 'react';
import { hesaplariGetir, kategorileriGetir, yinelenenEkle, yinelenenleriGetir, yinelenenleriUret, yineleneniDurdur } from '../api/butce.ts';
import type { Hesap, Kategori, YinelenenIslem } from '../tipler.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { apiMesaji, tlBicimle, tlMetnindenKurusa } from '../yardimci.ts';

function thisMonth() { const now = new Date(); return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`; }

export function YinelenenSayfasi() {
  const { token } = useOturum();
  const [items, setItems] = useState<YinelenenIslem[]>([]);
  const [accounts, setAccounts] = useState<Hesap[]>([]);
  const [categories, setCategories] = useState<Kategori[]>([]);
  const [accountId, setAccountId] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [amount, setAmount] = useState('');
  const [day, setDay] = useState('1');
  const [startMonth, setStartMonth] = useState(thisMonth());
  const [description, setDescription] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const expenses = categories.filter(item => item.tur === 'gider');

  async function load() {
    if (!token) return;
    setLoading(true); setError('');
    try {
      const [rows, accountRows, categoryRows] = await Promise.all([yinelenenleriGetir(token), hesaplariGetir(token), kategorileriGetir(token)]);
      setItems(rows); setAccounts(accountRows); setCategories(categoryRows);
      if (!accountId && accountRows[0]) setAccountId(String(accountRows[0].id));
      if (!categoryId && categoryRows.find(row => row.tur === 'gider')) setCategoryId(String(categoryRows.find(row => row.tur === 'gider')!.id));
    } catch (err) { setError(apiMesaji(err)); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load(); }, [token]);

  async function submit(event: FormEvent) {
    event.preventDefault(); if (!token) return;
    setSaving(true); setError(''); setNotice('');
    try {
      await yinelenenEkle(token, { hesapId: Number(accountId), kategoriId: Number(categoryId), tutarKurus: tlMetnindenKurusa(amount), aciklama: description.trim(), gun: Number(day), baslangicAyi: startMonth });
      setAmount(''); setDescription(''); setNotice('Aylık gider planı eklendi.'); await load();
    } catch (err) { setError(apiMesaji(err)); }
    finally { setSaving(false); }
  }
  async function generate() {
    if (!token || generating) return;
    setGenerating(true); setError(''); setNotice('');
    try { const result = await yinelenenleriUret(token, thisMonth()); setNotice(`${result.ay} için ${result.olusturulanIslemSayisi} işlem oluşturuldu.`); }
    catch (err) { setError(apiMesaji(err)); }
    finally { setGenerating(false); }
  }
  async function stop(item: YinelenenIslem) {
    if (!token || !window.confirm(`${item.kategoriAdi} planı durdurulsun mu? Geçmiş işlemler korunur.`)) return;
    try { await yineleneniDurdur(token, item.id); setNotice('Tekrarlama planı durduruldu.'); await load(); }
    catch (err) { setError(apiMesaji(err)); }
  }

  return <div className="page-wrap">
    <div className="page-heading"><div><span className="eyebrow">OTOMATİK PLANLAMA</span><h1>Tekrarlayan giderler</h1><p>Kira ve abonelik gibi aylık ödemeleri bir kez tanımla.</p></div><button className="button button-dark" disabled={generating} onClick={generate}>{generating ? 'Oluşturuluyor…' : 'Bu ayın işlemlerini oluştur'}</button></div>
    {notice && <div className="notice notice-success" role="status">{notice}</div>}{error && <div className="notice notice-error" role="alert">{error}</div>}
    <div className="account-layout"><section className="panel account-manager"><div className="panel-heading"><div><span className="eyebrow">AKTİF VE DURDURULAN</span><h2>Planların</h2></div></div>
      {loading ? <div className="skeleton" /> : items.length === 0 ? <div className="empty-state compact"><h3>Henüz plan yok</h3><p>Sağdaki formdan aylık bir gider tanımla.</p></div> : <div className="managed-account-list">{items.map(item => <article className="managed-account" key={item.id}><span className="account-symbol symbol-1">↻</span><div className="managed-account-main"><b>{item.aciklama || item.kategoriAdi}</b><small>{item.kategoriAdi} · her ayın {item.gun}. günü · {item.hesapAdi}</small><span className="balance">{tlBicimle(item.tutarKurus)} <small>başlangıç {item.baslangicAyi}</small></span></div>{item.aktif ? <button className="link-danger" onClick={() => stop(item)}>Durdur</button> : <span className="soft-chip">Durduruldu</span>}</article>)}</div>}
    </section><section className="panel form-panel"><div className="panel-heading"><div><span className="eyebrow">YENİ PLAN</span><h2>Aylık gider ekle</h2></div></div>
      <form className="stack-form" onSubmit={submit}><label>Hesap<select required value={accountId} onChange={event => setAccountId(event.target.value)}>{accounts.map(row => <option key={row.id} value={row.id}>{row.ad}</option>)}</select></label>
      <label>Gider kategorisi<select required value={categoryId} onChange={event => setCategoryId(event.target.value)}>{expenses.map((row: Kategori) => <option key={row.id} value={row.id}>{row.ad}</option>)}</select></label>
      <label>Tutar<div className="money-input"><input required inputMode="decimal" placeholder="0,00" value={amount} onChange={event => setAmount(event.target.value)} /><span>TRY</span></div></label>
      <div className="form-two-col"><label>Ayın günü<input type="number" required min="1" max="31" value={day} onChange={event => setDay(event.target.value)} /><small>Kısa aylarda ayın son gününe alınır.</small></label><label>İlk ay<input type="month" required value={startMonth} onChange={event => setStartMonth(event.target.value)} /></label></div>
      <label>Açıklama<input maxLength={240} placeholder="Örn. Ev kirası" value={description} onChange={event => setDescription(event.target.value)} /></label>
      <button className="button button-dark" disabled={saving || accounts.length === 0 || expenses.length === 0}>{saving ? 'Kaydediliyor…' : 'Planı kaydet'}</button></form>
    </section></div>
  </div>;
}
