import { useEffect, useMemo, useState, type FormEvent } from 'react';
import { Link, useNavigate, useParams } from 'react-router';
import { hesaplariGetir, islemEkle, islemGetir, islemGuncelle, kategorileriGetir } from '../api/butce.ts';
import type { Hesap, IslemTuru, Kategori } from '../tipler.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { apiMesaji, bugununTarihi, tlMetnindenKurusa } from '../yardimci.ts';

export function IslemFormu() {
  const { id } = useParams();
  const editing = Boolean(id && id !== 'yeni');
  const { token } = useOturum();
  const navigate = useNavigate();
  const [accounts, setAccounts] = useState<Hesap[]>([]);
  const [categories, setCategories] = useState<Kategori[]>([]);
  const [kind, setKind] = useState<IslemTuru>('gider');
  const [accountId, setAccountId] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [amount, setAmount] = useState('');
  const [date, setDate] = useState(bugununTarihi());
  const [description, setDescription] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!token) return;
    Promise.all([hesaplariGetir(token), kategorileriGetir(token), editing ? islemGetir(token, Number(id)) : Promise.resolve(null)])
      .then(([accountRows, categoryRows, item]) => {
        setAccounts(accountRows); setCategories(categoryRows);
        if (item) {
          setKind(item.tur); setAccountId(String(item.hesapId)); setCategoryId(String(item.kategoriId));
          setAmount(`${Math.floor(item.tutarKurus / 100)},${String(item.tutarKurus % 100).padStart(2, '0')}`);
          setDate(item.tarih); setDescription(item.aciklama);
        } else if (accountRows[0]) setAccountId(String(accountRows[0].id));
      }).catch(err => setError(apiMesaji(err))).finally(() => setLoading(false));
  }, [token, editing, id]);

  const options = useMemo(() => categories.filter(item => item.tur === kind), [categories, kind]);
  useEffect(() => { if (!options.some(item => String(item.id) === categoryId)) setCategoryId(options[0] ? String(options[0].id) : ''); }, [options, categoryId]);

  async function submit(event: FormEvent) {
    event.preventDefault(); setError(''); setSaving(true);
    try {
      if (!token) return;
      const data = { hesapId: Number(accountId), kategoriId: Number(categoryId), tutarKurus: tlMetnindenKurusa(amount), tarih: date, aciklama: description.trim() };
      if (editing) await islemGuncelle(token, Number(id), data);
      else await islemEkle(token, data);
      navigate('/islemler');
    } catch (err) { setError(apiMesaji(err)); }
    finally { setSaving(false); }
  }

  return <div className="page-wrap narrow-page"><div className="breadcrumb"><Link to="/islemler">İşlemler</Link><span>/</span>{editing ? 'İşlemi düzenle' : 'Yeni işlem'}</div>
    <div className="page-heading"><div><span className="eyebrow">HESAP HAREKETİ</span><h1>{editing ? 'İşlemi düzenle' : 'Yeni işlem ekle'}</h1><p>Gelir veya giderini hesabına kaydet.</p></div></div>
    {loading ? <div className="skeleton large-skeleton" /> : <section className="panel form-panel">
      {accounts.length === 0 ? <div className="empty-state"><h3>Önce bir hesap ekleyin</h3><p>İşlemi bağlayacağımız bir hesabınız henüz yok.</p><Link className="button button-dark" to="/hesaplar">Hesap ekle</Link></div> : <form onSubmit={submit} className="stack-form">
        <fieldset className="segmented"><legend>İşlem türü</legend><button type="button" className={kind === 'gider' ? 'selected expense-choice' : ''} onClick={() => setKind('gider')}>↘ Gider</button><button type="button" className={kind === 'gelir' ? 'selected income-choice' : ''} onClick={() => setKind('gelir')}>↗ Gelir</button></fieldset>
        <label>Tutar <span className="required-mark">*</span><div className="money-input"><input autoFocus required inputMode="decimal" placeholder="0,00" value={amount} onChange={e => setAmount(e.target.value)} /><span>TRY</span></div><small>Türk lirası kullanın. Örnek: 1250,50</small></label>
        <div className="form-two-col"><label>Kategori <span className="required-mark">*</span><select required value={categoryId} onChange={e => setCategoryId(e.target.value)}><option value="" disabled>Kategori seçin</option>{options.map(row => <option key={row.id} value={row.id}>{row.ad}{row.varsayilan ? ' · Varsayılan' : ''}</option>)}</select></label><label>Hesap <span className="required-mark">*</span><select required value={accountId} onChange={e => setAccountId(e.target.value)}>{accounts.map(row => <option key={row.id} value={row.id}>{row.ad}</option>)}</select></label></div>
        <div className="form-two-col"><label>Tarih <span className="required-mark">*</span><input required type="date" value={date} onChange={e => setDate(e.target.value)} /></label><label>Açıklama<input maxLength={240} placeholder="Kısa bir not ekle" value={description} onChange={e => setDescription(e.target.value)} /></label></div>
        {error && <div className="notice notice-error" role="alert">{error}</div>}
        <div className="form-actions"><Link className="button button-outline" to="/islemler">Vazgeç</Link><button disabled={saving || !categoryId} className="button button-dark">{saving ? 'Kaydediliyor…' : editing ? 'Değişiklikleri kaydet' : 'İşlemi kaydet'}</button></div>
      </form>}
    </section>}
  </div>;
}
