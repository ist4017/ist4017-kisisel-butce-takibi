import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { apiMesaji } from '../yardimci.ts';

export function GirisSayfasi() {
  const { girisYap } = useOturum();
  const navigate = useNavigate();
  const [kullaniciAdi, setKullaniciAdi] = useState('');
  const [sifre, setSifre] = useState('');
  const [hata, setHata] = useState('');
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setHata('');
    try { await girisYap(kullaniciAdi, sifre); navigate('/'); }
    catch (error) { setHata(apiMesaji(error)); }
    finally { setBusy(false); }
  }
  return <section className="auth-page"><div className="auth-card"><span className="eyebrow">TEKRAR HOŞ GELDİN</span><h1>Giriş yap</h1><p>Bütçene, hesaplarına ve aylık raporuna kaldığın yerden devam et.</p>
    <form onSubmit={submit}><label>Kullanıcı adı<input required minLength={3} autoComplete="username" value={kullaniciAdi} onChange={e => setKullaniciAdi(e.target.value)} /></label><label>Şifre<input required type="password" autoComplete="current-password" value={sifre} onChange={e => setSifre(e.target.value)} /></label>
      {hata && <div className="notice notice-error" role="alert">{hata}</div>}<button className="button button-dark button-wide" disabled={busy}>{busy ? 'Giriş yapılıyor…' : 'Giriş yap'}</button>
    </form><div className="auth-bottom">Hesabın yok mu? <Link to="/kayit">Ücretsiz hesap aç</Link></div>
  </div><aside className="auth-aside"><span>“</span><p>Bütçeni takip et. Geleceğine güvenle bak.</p><small>Denge — kişisel finansın.</small></aside></section>;
}
