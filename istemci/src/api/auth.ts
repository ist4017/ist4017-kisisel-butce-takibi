import type { Kullanici } from '../tipler.ts';
import { ApiHatasi, apiDelete, apiPost, TABAN_URL } from './istemci.ts';

export interface TokenCevabi { accessToken: string; tokenType: string }

export async function girisYap(kullaniciAdi: string, sifre: string): Promise<TokenCevabi> {
  const body = new URLSearchParams({ username: kullaniciAdi, password: sifre });
  const response = await fetch(`${TABAN_URL}/auth/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body,
  });
  if (!response.ok) {
    const detail = await response.json().catch(() => null);
    throw new ApiHatasi(response.status, detail);
  }
  const data = await response.json() as { access_token: string; token_type: string };
  return { accessToken: data.access_token, tokenType: data.token_type };
}

export function kayitOl(girdi: { kullaniciAdi: string; sifre: string }): Promise<Kullanici> {
  return apiPost<typeof girdi, Kullanici>('/auth/kayit', girdi);
}

// Oturumdaki kullanıcının hesabını ve tüm kişisel kayıtlarını siler.
export function hesabimiSil(token: string): Promise<void> {
  return apiDelete('/auth/ben', { token });
}
