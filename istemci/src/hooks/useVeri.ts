import { useEffect, useState } from 'react';
import { hataMesaji } from '../yardimci.ts';

// Ortak "tur" alanıyla ayırt edilen birleşim tipi: veri alanına yalnız
// tur === 'basarili' denetiminden sonra erişilebilir.
export type VeriDurumu<T> =
  { tur: 'yukleniyor' } | { tur: 'hata'; mesaj: string } | { tur: 'basarili'; veri: T };

// Bağımlılıklar değişince veriyi yeniden getirir. Önceki istek iptal edilir;
// böylece geç gelen eski cevap yeni verinin üstüne yazılmaz.
export function useVeri<T>(
  cagri: (signal: AbortSignal) => Promise<T>,
  bagimliliklar: unknown[],
): VeriDurumu<T> {
  const [durum, setDurum] = useState<VeriDurumu<T>>({ tur: 'yukleniyor' });

  useEffect(() => {
    const controller = new AbortController();
    setDurum({ tur: 'yukleniyor' });

    async function veriyiGetir() {
      try {
        const veri = await cagri(controller.signal);
        setDurum({ tur: 'basarili', veri });
      } catch (hata) {
        if (controller.signal.aborted) return;
        setDurum({ tur: 'hata', mesaj: hataMesaji(hata) });
      }
    }

    veriyiGetir();
    return () => controller.abort();
  }, bagimliliklar);

  return durum;
}
