import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import { useOturum } from '../hooks/useOturum.ts';
import { aylikRaporGetir, butceleriGetir, hesaplariGetir } from '../api/butce.ts';
import type { AylikRapor, Butce, Hesap } from '../tipler.ts';
import { apiMesaji, buAy, tlBicimle } from '../yardimci.ts';

export function GenelBakis() {
  const { token, kullanici } = useOturum();
  const [params, setParams] = useSearchParams();
  const monthParam = params.get('ay');
  const ay = monthParam && /^\d{4}-(0[1-9]|1[0-2])$/.test(monthParam) ? monthParam : buAy();
  const [rapor, setRapor] = useState<AylikRapor | null>(null);
  const [hesaplar, setHesaplar] = useState<Hesap[]>([]);
  const [butceler, setButceler] = useState<Butce[]>([]);
  const [yukleniyor, setYukleniyor] = useState(true);
  const [hata, setHata] = useState('');

  useEffect(() => {
    if (!token) return;
    setYukleniyor(true); setHata('');
    Promise.all([aylikRaporGetir(token, ay), hesaplariGetir(token), butceleriGetir(token, ay)])
      .then(([summary, accounts, budgets]) => { setRapor(summary); setHesaplar(accounts); setButceler(budgets); })
      .catch(error => setHata(apiMesaji(error)))
      .finally(() => setYukleniyor(false));
  }, [token, ay]);

  useEffect(() => {
    if (monthParam !== ay) {
      const next = new URLSearchParams(params);
      next.set('ay', ay);
      setParams(next, { replace: true });
    }
  }, [ay, monthParam, params, setParams]);

  const budgetsByCategory = new Map(butceler.map(item => [item.kategoriId, item]));
  return <div className="page-wrap">
    <div className="page-heading"><div><span className="eyebrow">MERHABA {kullanici?.kullaniciAdi.toLocaleUpperCase('tr-TR')}</span><h1>Paranın yönünü gör.</h1><p>Gelirlerini, harcamalarını ve hedeflerini tek ekranda takip et.</p></div><Link to="/islemler/yeni" className="button button-dark">＋ Yeni işlem</Link></div>
    <div className="toolbar"><div><span className="eyebrow">AYLIK RAPOR</span><h2>Genel bakış</h2></div><label className="month-picker"><span>Rapor ayı</span><input type="month" value={ay} onChange={event => { const next = new URLSearchParams(params); next.set('ay', event.target.value); setParams(next); }} /></label></div>
    {hata && <div className="notice notice-error" role="alert">{hata}</div>}
    {yukleniyor ? <div className="skeleton large-skeleton" /> : rapor && <>
      <div className="metric-grid">
        <article className="metric-card metric-green"><div className="metric-top"><span>Toplam gelir</span><span className="metric-icon">↗</span></div><strong>{tlBicimle(rapor.toplamGelirKurus)}</strong><small>Seçilen ayda hesaba giren</small></article>
        <article className="metric-card metric-peach"><div className="metric-top"><span>Toplam gider</span><span className="metric-icon">↘</span></div><strong>{tlBicimle(rapor.toplamGiderKurus)}</strong><small>Seçilen ayda yapılan harcama</small></article>
        <article className="metric-card metric-lilac"><div className="metric-top"><span>Net durum</span><span className="metric-icon">◌</span></div><strong>{tlBicimle(rapor.netKurus)}</strong><small>Gelir eksi gider</small></article>
      </div>
      <div className="dashboard-grid">
        <section className="panel"><div className="panel-heading"><div><span className="eyebrow">HARCAMA PLANI</span><h2>Bütçe ilerlemesi</h2></div><Link to="/butceler" className="text-link">Tüm bütçeler →</Link></div>
          {rapor.kategoriler.length === 0 ? <div className="empty-state"><span className="empty-illustration">◷</span><h3>Henüz harcama yok</h3><p>İlk işlemini eklediğinde aylık özetin burada görünür.</p><Link to="/islemler/yeni" className="button button-outline">İşlem ekle</Link></div> : <div className="budget-list">{rapor.kategoriler.map(row => {
            const budget = budgetsByCategory.get(row.kategoriId);
            const pct = budget?.yuzde ?? 0;
            return <div className="budget-row" key={row.kategoriId}><div className="budget-row-top"><div><b>{row.kategoriAdi}</b><small>{budget ? `${tlBicimle(row.harcananKurus)} / ${tlBicimle(budget.sinirKurus)}` : `${tlBicimle(row.harcananKurus)} harcandı · bütçe belirlenmedi`}</small></div>{budget && <span className={`percent ${pct >= 100 ? 'danger' : pct >= 80 ? 'warning' : ''}`}>%{pct}</span>}</div>
              {budget && <div className="progress-track"><div className={`progress-fill ${pct >= 100 ? 'danger' : pct >= 80 ? 'warning' : ''}`} style={{ width: `${Math.min(pct, 100)}%` }} /></div>}
            </div>;
          })}</div>}
        </section>
        <section className="panel accounts-panel"><div className="panel-heading"><div><span className="eyebrow">BAĞLI HESAPLAR</span><h2>Hesap bakiyeleri</h2></div><Link to="/hesaplar" className="text-link">Yönet →</Link></div>
          {hesaplar.length === 0 ? <div className="empty-state compact"><p>Önce bir hesap ekleyerek başlayın.</p><Link to="/hesaplar" className="text-link">Hesap ekle →</Link></div> : <div className="account-list">{hesaplar.map((account, index) => <div className="account-row" key={account.id}><span className={`account-symbol symbol-${index % 3}`}>{account.tur === 'nakit' ? '₺' : account.tur === 'kredi' ? '▰' : '▤'}</span><div><b>{account.ad}</b><small>{account.tur === 'nakit' ? 'Nakit' : account.tur === 'kredi' ? 'Kredi' : 'Banka hesabı'}</small></div><strong>{tlBicimle(account.bakiyeKurus)}</strong></div>)}</div>}
          <Link to="/islemler" className="recent-link">Son işlemleri gör <span>→</span></Link>
        </section>
      </div>
    </>}
  </div>;
}
