import { useContext } from 'react';
import { OturumContext } from '../context/OturumContext.tsx';

// Bağlamı tek yerde okur ve Provider dışında kullanımda anlaşılır hata verir.
export function useOturum() {
  const baglam = useContext(OturumContext);
  if (!baglam) {
    throw new Error('useOturum() yalnızca OturumProvider içinde kullanılabilir.');
  }
  return baglam;
}
