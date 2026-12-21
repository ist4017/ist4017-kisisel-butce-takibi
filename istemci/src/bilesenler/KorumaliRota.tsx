import type { ReactNode } from 'react';
import { Navigate } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';

interface KorumaliRotaProps {
  children: ReactNode;
  rolGerekli?: 'kullanici' | 'yonetici';
}

// Bekleyen oturumu gösterir, girişsiz kullanıcıyı yönlendirir ve rolü sınar.
export function KorumaliRota({ children, rolGerekli }: KorumaliRotaProps) {
  const { kullanici, yukleniyor } = useOturum();

  if (yukleniyor) {
    return <p className="sayfa-yukleniyor">Yükleniyor…</p>;
  }

  if (kullanici === null) {
    return <Navigate to="/giris" replace />;
  }

  if (rolGerekli && kullanici.rol !== rolGerekli) {
    return (
      <p className="sayfa-hata">
        Bu sayfayı görüntülemek için {rolGerekli} yetkisine sahip olmalısınız.
      </p>
    );
  }

  return <>{children}</>;
}
