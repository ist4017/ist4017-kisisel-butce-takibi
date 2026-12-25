// Sunucudaki rotalara karşılık gelen fonksiyonlar.
import type {
  AylikRapor,
  Butce,
  ButceGirdisi,
  Hesap,
  HesapGirdisi,
  Islem,
  IslemGirdisi,
  Kategori,
  KategoriGirdisi,
  YinelenenIslem,
  YinelenenIslemGirdisi,
  YonetimOzeti,
} from '../tipler.ts';
import { apiDelete, apiGet, apiPost, apiPut, istekGonder } from './istemci.ts';

type Token = string | null;

// --- Hesaplar ---

export function hesaplariGetir(token: Token, signal?: AbortSignal): Promise<Hesap[]> {
  return apiGet('/hesaplar', { token, signal });
}

export function hesapEkle(token: Token, girdi: HesapGirdisi): Promise<Hesap> {
  return apiPost('/hesaplar', girdi, { token });
}

export function hesapGuncelle(token: Token, id: number, girdi: HesapGirdisi): Promise<Hesap> {
  return apiPut(`/hesaplar/${id}`, girdi, { token });
}

export function hesapSil(token: Token, id: number): Promise<void> {
  return apiDelete(`/hesaplar/${id}`, { token });
}

// --- Kategoriler ---

export function kategorileriGetir(token: Token, signal?: AbortSignal): Promise<Kategori[]> {
  return apiGet('/kategoriler', { token, signal });
}

export function kategoriEkle(token: Token, girdi: KategoriGirdisi): Promise<Kategori> {
  return apiPost('/kategoriler', girdi, { token });
}

// --- İşlemler ---

export interface IslemSayfasi {
  islemler: Islem[];
  toplam: number;
}

// Toplam kayıt sayısı gövdede değil, X-Toplam-Kayit başlığında gelir.
export async function islemleriGetir(
  token: Token,
  sorgu: URLSearchParams,
  signal?: AbortSignal,
): Promise<IslemSayfasi> {
  const cevap = await istekGonder(`/islemler?${sorgu}`, { token, signal });
  return {
    islemler: (await cevap.json()) as Islem[],
    toplam: Number(cevap.headers.get('X-Toplam-Kayit')),
  };
}

export function islemGetir(token: Token, id: string, signal?: AbortSignal): Promise<Islem> {
  return apiGet(`/islemler/${id}`, { token, signal });
}

export function islemEkle(token: Token, girdi: IslemGirdisi): Promise<Islem> {
  return apiPost('/islemler', girdi, { token });
}

export function islemGuncelle(token: Token, id: number, girdi: IslemGirdisi): Promise<Islem> {
  return apiPut(`/islemler/${id}`, girdi, { token });
}

export function islemSil(token: Token, id: number): Promise<void> {
  return apiDelete(`/islemler/${id}`, { token });
}

export async function csvIndir(token: Token): Promise<Blob> {
  const cevap = await istekGonder('/islemler/csv/disari-aktar', { token });
  return cevap.blob();
}

export async function csvYukle(token: Token, dosya: File): Promise<number> {
  const form = new FormData();
  form.append('file', dosya);
  const cevap = await istekGonder('/islemler/csv/ice-aktar', { token, method: 'POST', body: form });
  const sonuc = (await cevap.json()) as { aktarilanIslemSayisi: number };
  return sonuc.aktarilanIslemSayisi;
}

// --- Bütçeler ve rapor ---

export function butceleriGetir(token: Token, ay: string, signal?: AbortSignal): Promise<Butce[]> {
  return apiGet(`/butceler?ay=${ay}`, { token, signal });
}

export function butceEkle(token: Token, girdi: ButceGirdisi): Promise<Butce> {
  return apiPost('/butceler', girdi, { token });
}

export function aylikRaporGetir(
  token: Token,
  ay: string,
  signal?: AbortSignal,
): Promise<AylikRapor> {
  return apiGet(`/raporlar/aylik?ay=${ay}`, { token, signal });
}

// --- Yinelenen işlemler ---

export function yinelenenleriGetir(token: Token, signal?: AbortSignal): Promise<YinelenenIslem[]> {
  return apiGet('/yinelenen', { token, signal });
}

export function yinelenenEkle(token: Token, girdi: YinelenenIslemGirdisi): Promise<YinelenenIslem> {
  return apiPost('/yinelenen', girdi, { token });
}

export function yinelenenleriUret(
  token: Token,
  ay: string,
): Promise<{ ay: string; olusturulanIslemSayisi: number }> {
  return apiPost(`/yinelenen/uret?ay=${ay}`, {}, { token });
}

export function yineleneniDurdur(token: Token, id: number): Promise<void> {
  return apiDelete(`/yinelenen/${id}`, { token });
}

// --- Yönetim ---

export function yonetimOzetiGetir(token: Token, signal?: AbortSignal): Promise<YonetimOzeti> {
  return apiGet('/yonetim/ozet', { token, signal });
}

export function varsayilanKategorileriGetir(
  token: Token,
  signal?: AbortSignal,
): Promise<Kategori[]> {
  return apiGet('/yonetim/kategoriler', { token, signal });
}

export function varsayilanKategoriEkle(token: Token, girdi: KategoriGirdisi): Promise<Kategori> {
  return apiPost('/yonetim/kategoriler', girdi, { token });
}

export function varsayilanKategoriGuncelle(
  token: Token,
  id: number,
  girdi: KategoriGirdisi,
): Promise<Kategori> {
  return apiPut(`/yonetim/kategoriler/${id}`, girdi, { token });
}
