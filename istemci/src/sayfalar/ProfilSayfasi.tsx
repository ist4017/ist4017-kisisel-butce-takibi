import { useState } from 'react';
import { useNavigate } from 'react-router';
import { hesabimiSil } from '../api/auth.ts';
import { HataMesaji } from '../bilesenler/HataMesaji.tsx';
import { useOturum } from '../hooks/useOturum.ts';
import { hataMesaji } from '../yardimci.ts';

export function ProfilSayfasi() {
  const { kullanici, token, cikisYap } = useOturum();
  const navigate = useNavigate();
  const [hata, setHata] = useState<string | null>(null);

  async function sil() {
    const onay = window.confirm(
      'Hesabın ve tüm bütçe kayıtların kalıcı olarak silinecek. Bu işlem geri alınamaz.',
    );
    if (!onay) return;
    setHata(null);
    try {
      await hesabimiSil(token);
      cikisYap();
      navigate('/giris');
    } catch (e) {
      setHata(hataMesaji(e));
    }
  }

  return (
    <div className="narrow-page">
      <div className="page-heading">
        <div>
          <h1>Profil</h1>
          <p>
            {kullanici?.kullaniciAdi} adıyla giriş yaptın. Hesap türün:{' '}
            {kullanici?.rol === 'yonetici' ? 'yönetici' : 'kullanıcı'}.
          </p>
        </div>
      </div>
      <section className="panel">
        <div className="panel-heading">
          <h2>Hesabı sil</h2>
        </div>
        <p>
          Hesapların, işlemlerin, bütçelerin, planların ve kendi kategorilerin birlikte silinir.
          Geri alınamaz; saklamak istersen önce İşlemler sayfasından CSV indir.
        </p>
        {hata && <HataMesaji mesaj={hata} />}
        <button type="button" className="button button-danger" onClick={sil}>
          Hesabımı kalıcı olarak sil
        </button>
      </section>
    </div>
  );
}
