import { useState, type FormEvent } from 'react';
import type { IslemTuru, KategoriGirdisi } from '../tipler.ts';
import { hataMesaji } from '../yardimci.ts';
import { HataMesaji } from './HataMesaji.tsx';

interface KategoriFormuProps {
  dugmeMetni: string;
  kaydet: (girdi: KategoriGirdisi) => Promise<void>;
}

// Kullanıcının ve yöneticinin kategori ekleme formu aynıdır; kaydet işlevi farklıdır.
export function KategoriFormu({ dugmeMetni, kaydet }: KategoriFormuProps) {
  const [ad, setAd] = useState('');
  const [tur, setTur] = useState<IslemTuru>('gider');
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);

  async function submitEt(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setHata(null);
    setGonderiliyor(true);
    try {
      await kaydet({ ad: ad.trim(), tur });
      setAd('');
    } catch (e) {
      setHata(hataMesaji(e));
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <form onSubmit={submitEt} className="stack-form">
      <label>
        Kategori adı
        <input
          required
          maxLength={80}
          placeholder="Örn. Sağlık"
          value={ad}
          onChange={(e) => setAd(e.target.value)}
        />
      </label>
      <label>
        Tür
        <select value={tur} onChange={(e) => setTur(e.target.value as IslemTuru)}>
          <option value="gider">Gider</option>
          <option value="gelir">Gelir</option>
        </select>
      </label>
      {hata && <HataMesaji mesaj={hata} />}
      <button disabled={gonderiliyor} className="button button-dark">
        {gonderiliyor ? 'Ekleniyor…' : dugmeMetni}
      </button>
    </form>
  );
}
