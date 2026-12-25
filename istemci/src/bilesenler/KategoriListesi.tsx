import type { Kategori } from '../tipler.ts';

interface KategoriListesiProps {
  kategoriler: Kategori[];
  // Verilirse her satırda "Düzenle" düğmesi görünür (yönetici sayfası).
  duzenle?: (kategori: Kategori) => void;
}

export function KategoriListesi({ kategoriler, duzenle }: KategoriListesiProps) {
  return (
    <div className="category-admin-list">
      {kategoriler.map((kategori) => (
        <article key={kategori.id}>
          <span className={`type-dot ${kategori.tur}`} />
          <span>{kategori.ad}</span>
          <span className="soft-chip">{kategori.tur === 'gelir' ? 'Gelir' : 'Gider'}</span>
          {duzenle && (
            <button type="button" className="text-link" onClick={() => duzenle(kategori)}>
              Düzenle
            </button>
          )}
        </article>
      ))}
    </div>
  );
}
