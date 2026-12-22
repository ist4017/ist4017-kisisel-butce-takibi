import { useEffect, useState, type FormEvent } from 'react';
import { hesapEkle, hesaplariGetir, hesapGuncelle, hesapSil } from '../api/butce.ts';
import type { Hesap, HesapTuru } from '../tipler.ts';
import { useOturum } from '../hooks/useOturum.ts';
import { apiMesaji, tlBicimle, tlMetnindenKurusa } from '../yardimci.ts';

export function HesaplarSayfasi() {
  const { token } = useOturum();
  const [accounts, setAccounts] = useState<Hesap[]>([]);
  const [name, setName] = useState('');
  const [kind, setKind] = useState<HesapTuru>('banka');
  const [opening, setOpening] = useState('0,00');
  const [editingId, setEditingId] = useState<number | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  async function load() {
    if (!token) return;
    try { setAccounts(await hesaplariGetir(token)); setError(''); }
    catch (err) { setError(apiMesaji(err)); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load(); }, [token]);

  function startEdit(item: Hesap) {
    setEditingId(item.id); setName(item.ad); setKind(item.tur);
    setOpening(`${Math.floor(item.acilisKurus / 100)},${String(item.acilisKurus % 100).padStart(2, '0')}`);
  }
  function reset() { setEditingId(null); setName(''); setKind('banka'); setOpening('0,00'); }
  async function submit(event: FormEvent) {
    event.preventDefault(); if (!token) return;
    setSaving(true); setError('');
    try {
      const data = { ad: name.trim(), tur: kind, acilisKurus: tlMetnindenKurusa(opening, true) };
      if (editingId) await hesapGuncelle(token, editingId, data); else await hesapEkle(token, data);
      reset(); await load();
    } catch (err) { setError(apiMesaji(err)); }
    finally { setSaving(false); }
  }
  async function remove(item: Hesap) {
    if (!token || !window.confirm(`“${item.ad}” hesabı ve bağlı işlemleri silinsin mi?`)) return;
    try { await hesapSil(token, item.id); await load(); } catch (err) { setError(apiMesaji(err)); }
  }

  return <div className="page-wrap"><div className="page-heading"><div><span className="eyebrow">HESAPLARIN</span><h1>Hesaplar</h1><p>Nakit, banka ve kredi hesaplarını bir arada takip et.</p></div><span className="soft-chip">{accounts.length} hesap</span></div>
    {error && <div className="notice notice-error" role="alert">{error}</div>}
    <div className="account-layout"><section className="panel account-manager"><div className="panel-heading"><div><span className="eyebrow">VARLIKLAR</span><h2>Hesap listesi</h2></div></div>
      {loading ? <div className="skeleton" /> : accounts.length === 0 ? <div className="empty-state compact"><h3>Henüz hesabın yok</h3><p>Sağdaki formdan ilk hesabını oluştur.</p></div> : <div className="managed-account-list">{accounts.map((item, index) => <article className="managed-account" key={item.id}><span className={`account-symbol symbol-${index % 3}`}>{item.tur === 'nakit' ? '₺' : item.tur === 'kredi' ? '▰' : '▤'}</span><div className="managed-account-main"><b>{item.ad}</b><small>{item.tur === 'nakit' ? 'Nakit' : item.tur === 'kredi' ? 'Kredi kartı' : 'Banka hesabı'}</small><span className="balance">{tlBicimle(item.bakiyeKurus)}</span></div><div className="row-actions"><button className="text-link" onClick={() => startEdit(item)}>Düzenle</button><button className="link-danger" onClick={() => remove(item)}>Sil</button></div></article>)}</div>}
    </section><section className="panel form-panel account-form-panel"><div className="panel-heading"><div><span className="eyebrow">{editingId ? 'HESABI DÜZENLE' : 'YENİ HESAP'}</span><h2>{editingId ? 'Hesap bilgileri' : 'Hesap ekle'}</h2></div></div>
      <form onSubmit={submit} className="stack-form"><label>Hesap adı<input required maxLength={80} placeholder="Örn. Günlük banka hesabı" value={name} onChange={e => setName(e.target.value)} /></label><label>Hesap türü<select value={kind} onChange={e => setKind(e.target.value as HesapTuru)}><option value="banka">Banka</option><option value="nakit">Nakit</option><option value="kredi">Kredi</option></select></label><label>Açılış bakiyesi <span className="required-mark">*</span><div className="money-input"><input required inputMode="decimal" value={opening} onChange={e => setOpening(e.target.value)} /><span>TRY</span></div><small>Mevcut bakiyen, kayıtlı işlemlerle hesaplanır.</small></label><div className="form-actions">{editingId && <button type="button" className="button button-outline" onClick={reset}>İptal</button>}<button disabled={saving} className="button button-dark">{saving ? 'Kaydediliyor…' : editingId ? 'Kaydet' : 'Hesabı oluştur'}</button></div></form>
    </section></div>
  </div>;
}
