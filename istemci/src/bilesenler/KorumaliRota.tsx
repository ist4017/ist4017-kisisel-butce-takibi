import type { ReactNode } from 'react';
import { Navigate } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { HataMesaji } from './HataMesaji.tsx';
import { Yukleniyor } from './Yukleniyor.tsx';

interface KorumaliRotaProps {
  children: ReactNode;
  rolGerekli?: 'yonetici';
}

// Girişsiz kullanıcıyı /giris'e yönlendirir (401'in arayüzdeki karşılığı), rolü
// yetmeyene mesaj gösterir (403'ün karşılığı). Asıl denetim her zaman sunucudadır.
export function KorumaliRota({ children, rolGerekli }: KorumaliRotaProps) {
  const { kullanici, yukleniyor } = useOturum();

  if (yukleniyor) {
    return <Yukleniyor />;
  }
  if (kullanici === null) {
    return <Navigate to="/giris" replace />;
  }
  if (rolGerekli && kullanici.rol !== rolGerekli) {
    return <HataMesaji mesaj="Bu sayfayı görüntülemek için yönetici yetkisi gerekir." />;
  }
  return <>{children}</>;
}
