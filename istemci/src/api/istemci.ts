// Bütün istekler bu dosyadan geçer: adres, token başlığı ve hata çevirisi tek yerdedir.
export const TABAN_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000';

// Sunucu 4xx/5xx döndüğünde fırlatılır; detail, cevaptaki "detail" alanıdır.
export class ApiHatasi extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, detail: unknown) {
    super(`API hatası: ${status}`);
    this.name = 'ApiHatasi';
    this.status = status;
    this.detail = detail;
  }
}

// Token'ın süresi dolunca (401) ne yapılacağını OturumProvider buraya bildirir.
let oturumBitinceCalistir: (() => void) | null = null;

export function oturumBitisiniDinle(islev: () => void): () => void {
  oturumBitinceCalistir = islev;
  return () => {
    oturumBitinceCalistir = null;
  };
}

interface IstekSecenekleri {
  token?: string | null;
  signal?: AbortSignal;
}

export async function istekGonder(
  yol: string,
  { token, headers, ...secenekler }: RequestInit & IstekSecenekleri = {},
): Promise<Response> {
  const basliklar = new Headers(headers);
  if (token) basliklar.set('Authorization', `Bearer ${token}`);
  const cevap = await fetch(`${TABAN_URL}${yol}`, { ...secenekler, headers: basliklar });
  if (!cevap.ok) {
    if (cevap.status === 401 && token) oturumBitinceCalistir?.();
    const govde = await cevap.json().catch(() => null);
    throw new ApiHatasi(cevap.status, govde?.detail);
  }
  return cevap;
}

export async function apiGet<T>(yol: string, secenekler: IstekSecenekleri = {}): Promise<T> {
  const cevap = await istekGonder(yol, secenekler);
  return (await cevap.json()) as T;
}

async function jsonGonder<TIn, TOut>(
  method: 'POST' | 'PUT',
  yol: string,
  govde: TIn,
  secenekler: IstekSecenekleri,
): Promise<TOut> {
  const cevap = await istekGonder(yol, {
    ...secenekler,
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(govde),
  });
  return (await cevap.json()) as TOut;
}

export function apiPost<TIn, TOut>(
  yol: string,
  govde: TIn,
  secenekler: IstekSecenekleri = {},
): Promise<TOut> {
  return jsonGonder('POST', yol, govde, secenekler);
}

export function apiPut<TIn, TOut>(
  yol: string,
  govde: TIn,
  secenekler: IstekSecenekleri = {},
): Promise<TOut> {
  return jsonGonder('PUT', yol, govde, secenekler);
}

// Sunucu silme isteklerine 204 döner; okunacak bir gövde yoktur.
export async function apiDelete(yol: string, secenekler: IstekSecenekleri = {}): Promise<void> {
  await istekGonder(yol, { ...secenekler, method: 'DELETE' });
}
