import { useEffect } from 'react';
import { BrowserRouter, Navigate, Outlet, Route, Routes, useNavigate } from 'react-router';
import { OturumProvider } from './context/OturumContext.tsx';
import { useOturum } from './hooks/useOturum.ts';
import { setUnauthorizedHandler } from './api/istemci.ts';
import { Duzen } from './bilesenler/Duzen.tsx';
import { KorumaliRota } from './bilesenler/KorumaliRota.tsx';
import { GirisSayfasi } from './sayfalar/GirisSayfasi.tsx';
import { KayitSayfasi } from './sayfalar/KayitSayfasi.tsx';
import { GenelBakis } from './sayfalar/GenelBakis.tsx';
import { IslemListesi } from './sayfalar/IslemListesi.tsx';
import { IslemFormu } from './sayfalar/IslemFormu.tsx';
import { HesaplarSayfasi } from './sayfalar/HesaplarSayfasi.tsx';
import { ButcelerSayfasi } from './sayfalar/ButcelerSayfasi.tsx';
import { YonetimSayfasi } from './sayfalar/YonetimSayfasi.tsx';
import { YinelenenSayfasi } from './sayfalar/YinelenenSayfasi.tsx';
import { KategorilerSayfasi } from './sayfalar/KategorilerSayfasi.tsx';

export function App() {
  return <BrowserRouter><OturumProvider><OturumSuresiYonlendirici /><Routes><Route element={<Duzen />}>
    <Route path="giris" element={<GirisSayfasi />} />
    <Route path="kayit" element={<KayitSayfasi />} />
    <Route element={<KorumaliRota><Outlet /></KorumaliRota>}>
      <Route index element={<GenelBakis />} />
      <Route path="islemler" element={<IslemListesi />} />
      <Route path="islemler/yeni" element={<IslemFormu />} />
      <Route path="islemler/:id" element={<IslemFormu />} />
      <Route path="hesaplar" element={<HesaplarSayfasi />} />
      <Route path="butceler" element={<ButcelerSayfasi />} />
      <Route path="yinelenen" element={<YinelenenSayfasi />} />
      <Route path="kategoriler" element={<KategorilerSayfasi />} />
      <Route path="yonetim" element={<KorumaliRota rolGerekli="yonetici"><YonetimSayfasi /></KorumaliRota>} />
    </Route>
    <Route path="*" element={<Navigate to="/" replace />} />
  </Route></Routes></OturumProvider></BrowserRouter>;
}

function OturumSuresiYonlendirici() {
  const { cikisYap } = useOturum();
  const navigate = useNavigate();
  useEffect(() => setUnauthorizedHandler(() => {
    cikisYap();
    navigate('/giris', { replace: true });
  }), [cikisYap, navigate]);
  return null;
}
