import { Link, NavLink, Outlet, useNavigate } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { hesabimiSil } from '../api/auth.ts';
import { apiMesaji } from '../yardimci.ts';

export function Duzen() {
  const { kullanici, token, cikisYap } = useOturum();
  const navigate = useNavigate();
  async function hesabiSil() {
    if (!token || !window.confirm('Hesabın ve tüm bütçe kayıtların kalıcı olarak silinecek. Bu işlem geri alınamaz.')) return;
    try { await hesabimiSil(token); cikisYap(); navigate('/giris'); }
    catch (err) { window.alert(apiMesaji(err)); }
  }
  return <div className="app-shell">
    {kullanici ? <>
      <aside className="sidebar">
        <Link to="/" className="brand"><span className="brand-mark">₺</span><span className="brand-name">Denge<small>Kişisel finansın</small></span></Link>
        <div className="nav-caption">ÇALIŞMA ALANI</div>
        <nav className="side-nav">
          <NavLink to="/" end><span className="nav-icon">◫</span>Genel bakış</NavLink>
          <NavLink to="/islemler"><span className="nav-icon">↕</span>İşlemler</NavLink>
          <NavLink to="/hesaplar"><span className="nav-icon">▤</span>Hesaplar</NavLink>
          <NavLink to="/butceler"><span className="nav-icon">◷</span>Aylık bütçeler</NavLink>
          <NavLink to="/yinelenen"><span className="nav-icon">⟳</span>Tekrarlayan giderler</NavLink>
          <NavLink to="/kategoriler"><span className="nav-icon">◈</span>Kategoriler</NavLink>
          {kullanici.rol === 'yonetici' && <><div className="nav-caption nav-caption-spaced">YÖNETİM</div><NavLink to="/yonetim"><span className="nav-icon">⌂</span>Yönetici özeti</NavLink></>}
        </nav>
        <button className="link-danger" style={{ color: "#f4b5b0", textAlign: "left", padding: "0 12px 10px" }} onClick={hesabiSil}>Hesabımı sil</button>
        <div className="sidebar-bottom"><span className="avatar">{kullanici.kullaniciAdi.slice(0, 1).toUpperCase()}</span><div className="identity"><b>{kullanici.kullaniciAdi}</b><small>{kullanici.rol === 'yonetici' ? 'Yönetici' : 'Kişisel hesap'}</small></div><button title="Çıkış yap" className="icon-button" onClick={() => { cikisYap(); navigate('/giris'); }}>↗</button></div>
      </aside>
      <main className="main-area"><header className="mobile-header"><Link to="/" className="brand"><span className="brand-mark">₺</span><span className="brand-name">Denge</span></Link><button className="link-danger" onClick={hesabiSil}>Hesabı sil</button><button className="button button-quiet" onClick={() => { cikisYap(); navigate('/giris'); }}>Çıkış</button></header>
        <nav className="mobile-nav" aria-label="Ana menü">
          <NavLink to="/" end>Genel bakış</NavLink><NavLink to="/islemler">İşlemler</NavLink><NavLink to="/hesaplar">Hesaplar</NavLink><NavLink to="/butceler">Bütçeler</NavLink><NavLink to="/yinelenen">Tekrarlayan</NavLink><NavLink to="/kategoriler">Kategoriler</NavLink>
          {kullanici.rol === 'yonetici' && <NavLink to="/yonetim">Yönetim</NavLink>}
        </nav><Outlet /></main>
    </> : <main className="guest-area"><header className="guest-header"><Link to="/giris" className="brand"><span className="brand-mark">₺</span><span className="brand-name">Denge<small>Kişisel finansın</small></span></Link><div><Link to="/giris" className="text-link">Giriş</Link><Link to="/kayit" className="button button-dark">Ücretsiz hesap aç</Link></div></header><Outlet /></main>}
  </div>;
}
