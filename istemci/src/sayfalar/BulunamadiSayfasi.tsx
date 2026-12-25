import { Link } from 'react-router';

export function BulunamadiSayfasi() {
  return (
    <div>
      <div className="empty-state">
        <h1>404 — Sayfa bulunamadı</h1>
        <p>Aradığın adres için tanımlı bir sayfa yok.</p>
        <Link to="/" className="button button-dark">
          Ana sayfaya dön
        </Link>
      </div>
    </div>
  );
}
