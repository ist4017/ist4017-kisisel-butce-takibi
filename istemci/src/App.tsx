import { BrowserRouter, Outlet, Route, Routes } from 'react-router';
import { OturumProvider } from './context/OturumContext.tsx';
import { Duzen } from './bilesenler/Duzen.tsx';
import { KorumaliRota } from './bilesenler/KorumaliRota.tsx';
import { BulunamadiSayfasi } from './sayfalar/BulunamadiSayfasi.tsx';
import { ButcelerSayfasi } from './sayfalar/ButcelerSayfasi.tsx';
import { GenelBakis } from './sayfalar/GenelBakis.tsx';
import { GirisSayfasi } from './sayfalar/GirisSayfasi.tsx';
import { HesaplarSayfasi } from './sayfalar/HesaplarSayfasi.tsx';
import { IslemFormu } from './sayfalar/IslemFormu.tsx';
import { IslemListesi } from './sayfalar/IslemListesi.tsx';
import { KategorilerSayfasi } from './sayfalar/KategorilerSayfasi.tsx';
import { KayitSayfasi } from './sayfalar/KayitSayfasi.tsx';
import { ProfilSayfasi } from './sayfalar/ProfilSayfasi.tsx';
import { YinelenenSayfasi } from './sayfalar/YinelenenSayfasi.tsx';
import { YonetimSayfasi } from './sayfalar/YonetimSayfasi.tsx';

// Giriş ve kayıt dışındaki bütün sayfalar tek bir KorumaliRota ile sarılıdır.
export function App() {
  return (
    <BrowserRouter>
      <OturumProvider>
        <Routes>
          <Route element={<Duzen />}>
            <Route path="giris" element={<GirisSayfasi />} />
            <Route path="kayit" element={<KayitSayfasi />} />
            <Route
              element={
                <KorumaliRota>
                  <Outlet />
                </KorumaliRota>
              }
            >
              <Route index element={<GenelBakis />} />
              <Route path="islemler" element={<IslemListesi />} />
              <Route path="islemler/yeni" element={<IslemFormu />} />
              <Route path="islemler/:id" element={<IslemFormu />} />
              <Route path="hesaplar" element={<HesaplarSayfasi />} />
              <Route path="butceler" element={<ButcelerSayfasi />} />
              <Route path="yinelenen" element={<YinelenenSayfasi />} />
              <Route path="kategoriler" element={<KategorilerSayfasi />} />
              <Route path="profil" element={<ProfilSayfasi />} />
              <Route
                path="yonetim"
                element={
                  <KorumaliRota rolGerekli="yonetici">
                    <YonetimSayfasi />
                  </KorumaliRota>
                }
              />
            </Route>
            <Route path="*" element={<BulunamadiSayfasi />} />
          </Route>
        </Routes>
      </OturumProvider>
    </BrowserRouter>
  );
}
