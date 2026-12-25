import type { Kullanici } from '../tipler.ts';
import { apiDelete, apiPost, istekGonder } from './istemci.ts';

// OAuth2 standardı gereği gövde JSON değil form-encoded'dır (URLSearchParams).
export async function girisYap(kullaniciAdi: string, sifre: string): Promise<string> {
  const cevap = await istekGonder('/auth/token', {
    method: 'POST',
    body: new URLSearchParams({ username: kullaniciAdi, password: sifre }),
  });
  const veri = (await cevap.json()) as { access_token: string };
  return veri.access_token;
}

export function kayitOl(kullaniciAdi: string, sifre: string): Promise<Kullanici> {
  return apiPost('/auth/kayit', { kullaniciAdi, sifre });
}

// Oturumdaki kullanıcının hesabını ve bütün kişisel kayıtlarını siler.
export function hesabimiSil(token: string | null): Promise<void> {
  return apiDelete('/auth/ben', { token });
}
