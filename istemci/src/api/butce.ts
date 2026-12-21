import { apiDelete, apiGet, apiPost, apiPut } from './istemci.ts';
import type { AylikRapor, Butce, Hesap, Islem, IslemTuru, Kategori, YonetimOzeti, YinelenenIslem } from '../tipler.ts';

export const hesaplariGetir = (token: string) => apiGet<Hesap[]>('/hesaplar', { token });
export const hesapEkle = (token: string, data: { ad: string; tur: string; acilisKurus: number }) => apiPost<typeof data, Hesap>('/hesaplar', data, { token });
export const hesapGuncelle = (token: string, id: number, data: { ad: string; tur: string; acilisKurus: number }) => apiPut<typeof data, Hesap>(`/hesaplar/${id}`, data, { token });
export const hesapSil = (token: string, id: number) => apiDelete(`/hesaplar/${id}`, { token });

export const kategorileriGetir = (token: string) => apiGet<Kategori[]>('/kategoriler', { token });
export const kategoriEkle = (token: string, data: { ad: string; tur: IslemTuru }) => apiPost<typeof data, Kategori>('/kategoriler', data, { token });

export interface IslemFiltre { baslangic?: string; bitis?: string; hesapId?: number; kategoriId?: number; tur?: IslemTuru; sayfa?: number; boyut?: number }
export function islemleriGetir(token: string, filters: IslemFiltre = {}) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) if (value !== undefined && value !== '') query.set(key, String(value));
  return apiGet<Islem[]>(`/islemler${query.size ? `?${query.toString()}` : ''}`, { token });
}
export const islemGetir = (token: string, id: number) => apiGet<Islem>(`/islemler/${id}`, { token });
export const islemEkle = (token: string, data: Omit<Islem, 'id' | 'kategoriAdi' | 'tur' | 'hesapAdi'>) => apiPost<typeof data, Islem>('/islemler', data, { token });
export const islemGuncelle = (token: string, id: number, data: Omit<Islem, 'id' | 'kategoriAdi' | 'tur' | 'hesapAdi'>) => apiPut<typeof data, Islem>(`/islemler/${id}`, data, { token });
export const islemSil = (token: string, id: number) => apiDelete(`/islemler/${id}`, { token });

export const butceleriGetir = (token: string, ay: string) => apiGet<Butce[]>(`/butceler?ay=${encodeURIComponent(ay)}`, { token });
export const butceEkle = (token: string, data: { kategoriId: number; ay: string; sinirKurus: number }) => apiPost<typeof data, Butce>('/butceler', data, { token });
export const aylikRaporGetir = (token: string, ay: string) => apiGet<AylikRapor>(`/raporlar/aylik?ay=${encodeURIComponent(ay)}`, { token });
export const yonetimOzetiGetir = (token: string) => apiGet<YonetimOzeti>('/yonetim/ozet', { token });
export const varsayilanKategorileriGetir = (token: string) => apiGet<Kategori[]>('/yonetim/kategoriler', { token });
export const varsayilanKategoriEkle = (token: string, data: { ad: string; tur: IslemTuru }) => apiPost<typeof data, Kategori>('/yonetim/kategoriler', data, { token });
export const varsayilanKategoriGuncelle = (token: string, id: number, data: { ad: string; tur: IslemTuru }) => apiPut<typeof data, Kategori>(`/yonetim/kategoriler/${id}`, data, { token });

export const yinelenenleriGetir = (token: string) => apiGet<YinelenenIslem[]>('/yinelenen', { token });
export const yinelenenEkle = (token: string, data: { hesapId: number; kategoriId: number; tutarKurus: number; aciklama: string; gun: number; baslangicAyi: string }) => apiPost<typeof data, YinelenenIslem>('/yinelenen', data, { token });
export const yinelenenleriUret = (token: string, ay: string) => apiPost<Record<string, never>, { ay: string; olusturulanIslemSayisi: number }>(`/yinelenen/uret?ay=${encodeURIComponent(ay)}`, {}, { token });
export const yineleneniDurdur = (token: string, id: number) => apiDelete(`/yinelenen/${id}`, { token });
