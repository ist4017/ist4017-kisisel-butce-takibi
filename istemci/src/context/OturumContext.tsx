import { createContext, useEffect, useState, type ReactNode } from 'react';
import type { Kullanici } from '../tipler.ts';
import { girisYap as girisYapApi, kayitOl as kayitOlApi } from '../api/auth.ts';
import { oturumBitisiniDinle } from '../api/istemci.ts';

export interface OturumBaglami {
  kullanici: Kullanici | null;
  token: string | null;
  yukleniyor: boolean;
  girisYap: (kullaniciAdi: string, sifre: string) => Promise<void>;
  kayitOl: (kullaniciAdi: string, sifre: string) => Promise<void>;
  cikisYap: () => void;
}

export const OturumContext = createContext<OturumBaglami | null>(null);

const TOKEN_ANAHTARI = 'butce-token';
const KULLANICI_ANAHTARI = 'butce-kullanici';

// JWT'nin orta parçasını (payload) okur. Bu bir doğrulama değildir: payload
// şifreli değil yalnız kodludur, imzayı sunucu her istekte kendisi denetler.
function jwtPayloadCoz(token: string): { sub: string; rol: Kullanici['rol'] } {
  const payloadBolumu = token.split('.')[1];
  return JSON.parse(atob(payloadBolumu.replaceAll('-', '+').replaceAll('_', '/')));
}

export function OturumProvider({ children }: { children: ReactNode }) {
  const [kullanici, setKullanici] = useState<Kullanici | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [yukleniyor, setYukleniyor] = useState(true);

  // Sayfa yenilenince oturumu localStorage'dan geri yükler.
  useEffect(() => {
    const kayitliToken = localStorage.getItem(TOKEN_ANAHTARI);
    const kayitliKullanici = localStorage.getItem(KULLANICI_ANAHTARI);
    if (kayitliToken && kayitliKullanici) {
      try {
        setKullanici(JSON.parse(kayitliKullanici) as Kullanici);
        setToken(kayitliToken);
      } catch {
        cikisYap(); // kayıt bozulmuşsa uygulama çökmesin, yeniden giriş istensin
      }
    }
    setYukleniyor(false);
  }, []);

  // Token geçersizleşince (401) çıkış yapılır; KorumaliRota /giris'e yönlendirir.
  useEffect(() => oturumBitisiniDinle(cikisYap), []);

  function oturumuKaydet(yeniToken: string, yeniKullanici: Kullanici) {
    setToken(yeniToken);
    setKullanici(yeniKullanici);
    localStorage.setItem(TOKEN_ANAHTARI, yeniToken);
    localStorage.setItem(KULLANICI_ANAHTARI, JSON.stringify(yeniKullanici));
  }

  async function girisYap(kullaniciAdi: string, sifre: string) {
    const yeniToken = await girisYapApi(kullaniciAdi, sifre);
    const { sub, rol } = jwtPayloadCoz(yeniToken);
    oturumuKaydet(yeniToken, { id: Number(sub), kullaniciAdi, rol });
  }

  // Kayıttan sonra kullanıcı ayrıca giriş yapmak zorunda kalmaz.
  async function kayitOl(kullaniciAdi: string, sifre: string) {
    await kayitOlApi(kullaniciAdi, sifre);
    await girisYap(kullaniciAdi, sifre);
  }

  function cikisYap() {
    setToken(null);
    setKullanici(null);
    localStorage.removeItem(TOKEN_ANAHTARI);
    localStorage.removeItem(KULLANICI_ANAHTARI);
  }

  return (
    <OturumContext.Provider value={{ kullanici, token, yukleniyor, girisYap, kayitOl, cikisYap }}>
      {children}
    </OturumContext.Provider>
  );
}
