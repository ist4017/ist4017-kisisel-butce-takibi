import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { ApiHatasi } from '../api/istemci.ts';
import { useOturum } from '../hooks/useOturum.ts';

export function KayitSayfasi() {
  const { kayitOl } = useOturum();
  const navigate = useNavigate();
  const [kullaniciAdi, setKullaniciAdi] = useState('');
  const [sifre, setSifre] = useState('');
  const [hata, setHata] = useState('');
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setHata('');
    try { await kayitOl(kullaniciAdi, '', sifre); navigate('/'); }
    catch (e) { setHata(e instanceof ApiHatasi && e.status === 409 ? 'Bu kullanici adi zaten alinmis.' : 'Kayit olusturulamadi. Bilgileri kontrol edip yeniden deneyin.'); }
    finally { setBusy(false); }
  }
  return <section className="auth-page"><div className="auth-card"><span className="eyebrow">DENGE'YE KATIL</span><h1>Hesabını oluştur</h1><p>Gelir ve giderlerini bir arada görmek için ücretsiz hesabını aç.</p>
    <form onSubmit={submit}><label>Kullanıcı adı<input required minLength={3} maxLength={40} pattern="[A-Za-z0-9_.-]+" autoComplete="username" value={kullaniciAdi} onChange={e => setKullaniciAdi(e.target.value)} /><small>3–40 karakter; harf, sayı, nokta ve tire</small></label><label>Şifre<input required type="password" minLength={8} maxLength={72} autoComplete="new-password" value={sifre} onChange={e => setSifre(e.target.value)} /><small>En az 8 karakter</small></label>
      {hata && <div className="notice notice-error" role="alert">{hata}</div>}<button className="button button-dark button-wide" disabled={busy}>{busy ? 'Hesap oluşturuluyor…' : 'Ücretsiz hesap aç'}</button>
    </form><div className="auth-bottom">Hesabın var mı? <Link to="/giris">Giriş yap</Link></div>
  </div><aside className="auth-aside"><span>✳</span><p>Paranın nereye gittiğini bilmek, yeni bir başlangıçtır.</p><small>Denge ile bütçen senin kontrolünde.</small></aside></section>;
}
