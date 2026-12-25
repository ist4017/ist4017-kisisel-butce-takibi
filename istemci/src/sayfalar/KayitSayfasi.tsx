import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { TanitimPaneli } from '../bilesenler/TanitimPaneli.tsx';
import { useOturum } from '../hooks/useOturum.ts';
import { hataMesaji } from '../yardimci.ts';

export function KayitSayfasi() {
  const [kullaniciAdi, setKullaniciAdi] = useState('');
  const [sifre, setSifre] = useState('');
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const { kayitOl } = useOturum();
  const navigate = useNavigate();

  async function submitEt(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setHata(null);
    setGonderiliyor(true);
    try {
      await kayitOl(kullaniciAdi, sifre);
      navigate('/');
    } catch (e) {
      setHata(hataMesaji(e));
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <section className="auth-page">
      <div className="auth-card">
        <h1>Hesap aç</h1>
        <p>Bir kullanıcı adı ve şifre yeter, e-posta istemiyoruz.</p>
        <form onSubmit={submitEt}>
          <label>
            Kullanıcı adı
            <input
              required
              minLength={3}
              maxLength={40}
              pattern="[A-Za-z0-9_.\-]+"
              autoComplete="username"
              value={kullaniciAdi}
              onChange={(e) => setKullaniciAdi(e.target.value)}
            />
            <small>3–40 karakter; İngilizce harf, rakam, nokta, tire ve alt çizgi</small>
          </label>
          <label>
            Şifre
            <input
              required
              type="password"
              minLength={8}
              maxLength={72}
              autoComplete="new-password"
              value={sifre}
              onChange={(e) => setSifre(e.target.value)}
            />
            <small>En az 8 karakter</small>
          </label>
          {hata && <HataMesaji mesaj={hata} />}
          <button className="button button-dark button-wide" disabled={gonderiliyor}>
            {gonderiliyor ? 'Hesap açılıyor…' : 'Hesap aç'}
          </button>
        </form>
        <div className="auth-bottom">
          Hesabın var mı? <Link to="/giris">Giriş yap</Link>
        </div>
      </div>
      <TanitimPaneli />
    </section>
  );
}
