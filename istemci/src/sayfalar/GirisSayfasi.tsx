import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { TanitimPaneli } from '../bilesenler/TanitimPaneli.tsx';
import { useOturum } from '../hooks/useOturum.ts';
import { hataMesaji } from '../yardimci.ts';

export function GirisSayfasi() {
  const [kullaniciAdi, setKullaniciAdi] = useState('');
  const [sifre, setSifre] = useState('');
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const { girisYap } = useOturum();
  const navigate = useNavigate();

  async function submitEt(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setHata(null);
    setGonderiliyor(true);
    try {
      await girisYap(kullaniciAdi, sifre);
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
        <h1>Giriş yap</h1>
        <p>Defterin bıraktığın gibi duruyor.</p>
        <form onSubmit={submitEt}>
          <label>
            Kullanıcı adı
            <input
              required
              autoComplete="username"
              value={kullaniciAdi}
              onChange={(e) => setKullaniciAdi(e.target.value)}
            />
          </label>
          <label>
            Şifre
            <input
              required
              type="password"
              autoComplete="current-password"
              value={sifre}
              onChange={(e) => setSifre(e.target.value)}
            />
          </label>
          {hata && <HataMesaji mesaj={hata} />}
          <button className="button button-dark button-wide" disabled={gonderiliyor}>
            {gonderiliyor ? 'Giriş yapılıyor…' : 'Giriş yap'}
          </button>
        </form>
        <div className="auth-bottom">
          Hesabın yok mu? <Link to="/kayit">Hesap aç</Link>
        </div>
      </div>
      <TanitimPaneli />
    </section>
  );
}
