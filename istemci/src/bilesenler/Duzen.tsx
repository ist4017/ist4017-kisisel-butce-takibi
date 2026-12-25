import { Link, NavLink, Outlet, useNavigate } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';

const MENU = [
  { yol: '/', ad: 'Özet' },
  { yol: '/islemler', ad: 'İşlemler' },
  { yol: '/hesaplar', ad: 'Hesaplar' },
  { yol: '/butceler', ad: 'Bütçeler' },
  { yol: '/yinelenen', ad: 'Tekrarlayanlar' },
  { yol: '/kategoriler', ad: 'Kategoriler' },
];

// Bütün sayfaların ortak çerçevesi; <Outlet /> eşleşen sayfanın yeridir.
export function Duzen() {
  const { kullanici, cikisYap } = useOturum();
  const navigate = useNavigate();

  function cikisYapVeYonlendir() {
    cikisYap();
    navigate('/giris');
  }

  const menu = kullanici?.rol === 'yonetici' ? [...MENU, { yol: '/yonetim', ad: 'Yönetim' }] : MENU;

  return (
    <>
      <header className="app-header">
        <div className="header-row">
          <Link to="/" className="brand">
            <img src="/logo.svg" alt="" className="brand-mark" />
            Çetele
          </Link>
          {kullanici ? (
            <div className="user-area">
              <Link to="/profil" className="profile-link" title="Profil">
                {kullanici.kullaniciAdi}
              </Link>
              <button type="button" className="header-button" onClick={cikisYapVeYonlendir}>
                Çıkış yap
              </button>
            </div>
          ) : (
            <div className="user-area">
              <Link to="/giris">Giriş yap</Link>
              <Link to="/kayit" className="header-button">
                Hesap aç
              </Link>
            </div>
          )}
        </div>
        {kullanici && (
          <nav className="tab-nav" aria-label="Ana menü">
            {menu.map((oge) => (
              <NavLink key={oge.yol} to={oge.yol} end={oge.yol === '/'}>
                {oge.ad}
              </NavLink>
            ))}
          </nav>
        )}
      </header>
      <main className="main-area">
        <Outlet />
      </main>
    </>
  );
}
