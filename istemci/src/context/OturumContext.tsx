import { createContext, useCallback, useEffect, useState, type ReactNode } from 'react';
import type { Kullanici } from '../tipler.ts';
import { girisYap as girisYapApi, kayitOl as kayitOlApi } from '../api/auth.ts';

export interface OturumBaglami {
  kullanici: Kullanici | null;
  token: string | null;
  yukleniyor: boolean;
  girisYap: (kullaniciAdi: string, sifre: string) => Promise<void>;
  kayitOl: (kullaniciAdi: string, eposta: string, sifre: string) => Promise<void>;
  cikisYap: () => void;
}

export const OturumContext = createContext<OturumBaglami | null>(null);
const TOKEN_KEY = 'butce-token';
const USER_KEY = 'butce-kullanici';

function jwtKullanici(token: string, kullaniciAdi: string): Kullanici {
  const [, part] = token.split('.');
  const normalized = part.replace(/-/g, '+').replace(/_/g, '/').padEnd(Math.ceil(part.length / 4) * 4, '=');
  const claims = JSON.parse(atob(normalized)) as { sub: string; rol: Kullanici['rol'] };
  return { id: Number(claims.sub), kullaniciAdi, rol: claims.rol };
}

export function OturumProvider({ children }: { children: ReactNode }) {
  const [kullanici, setKullanici] = useState<Kullanici | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [yukleniyor, setYukleniyor] = useState(true);

  useEffect(() => {
    const savedToken = localStorage.getItem(TOKEN_KEY);
    const savedUser = localStorage.getItem(USER_KEY);
    if (savedToken && savedUser) {
      try {
        setToken(savedToken);
        setKullanici(JSON.parse(savedUser) as Kullanici);
      } catch {
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(USER_KEY);
      }
    }
    setYukleniyor(false);
  }, []);

  function save(newToken: string, user: Kullanici) {
    setToken(newToken);
    setKullanici(user);
    localStorage.setItem(TOKEN_KEY, newToken);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  }

  async function girisYap(kullaniciAdi: string, sifre: string) {
    const cevap = await girisYapApi(kullaniciAdi, sifre);
    save(cevap.accessToken, jwtKullanici(cevap.accessToken, kullaniciAdi));
  }

  async function kayitOl(kullaniciAdi: string, _eposta: string, sifre: string) {
    const user = await kayitOlApi({ kullaniciAdi, sifre });
    const cevap = await girisYapApi(kullaniciAdi, sifre);
    save(cevap.accessToken, user);
  }

  const cikisYap = useCallback(() => {
    setToken(null);
    setKullanici(null);
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  }, []);

  return <OturumContext.Provider value={{ kullanici, token, yukleniyor, girisYap, kayitOl, cikisYap }}>
    {children}
  </OturumContext.Provider>;
}
