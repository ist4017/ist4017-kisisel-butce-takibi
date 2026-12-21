// Genel amaçlı, tiplenmiş fetch sarmalayıcıları. API hata yanıtları burada
// tek bir yerde dönüştürülür ve oturum süresi dolarsa bildirim gönderilir.
export const TABAN_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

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

type UnauthorizedHandler = () => void;
let unauthorizedHandler: UnauthorizedHandler | null = null;

export function setUnauthorizedHandler(handler: UnauthorizedHandler): () => void {
  unauthorizedHandler = handler;
  return () => { if (unauthorizedHandler === handler) unauthorizedHandler = null; };
}

export function handleUnauthorizedResponse(response: Response, authenticated: boolean): void {
  if (authenticated && response.status === 401) unauthorizedHandler?.();
}

interface IstekSecenekleri {
  signal?: AbortSignal;
  // Token her çağrıda açıkça verilir; modül düzeyinde saklanmaz.
  token?: string | null;
}

function yetkiBasligi(token?: string | null): Record<string, string> {
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function cevabiIsle<T>(response: Response, authenticated = false): Promise<T> {
  if (!response.ok) {
    handleUnauthorizedResponse(response, authenticated);
    // response.ok false olsa da bu bir AĞ hatası DEĞİLDİR — sunucu bir
    // cevap ÜRETMİŞTİR (401/403/404/409/422 vb.); gövdeyi hata detayı olarak okur.
    const detail = await response.json().catch(() => null);
    throw new ApiHatasi(response.status, detail);
  }
  if (response.status === 204) {
    // 204 No Content: gövde YOKTUR, response.json() çağırmak hata verir.
    return undefined as T;
  }
  return (await response.json()) as T;
}

export async function apiGet<T>(
  yol: string,
  { signal, token }: IstekSecenekleri = {},
): Promise<T> {
  const response = await fetch(`${TABAN_URL}${yol}`, {
    signal,
    headers: yetkiBasligi(token),
  });
  return cevabiIsle<T>(response, Boolean(token));
}
export async function apiPost<TIn, TOut>(
  yol: string,
  govde: TIn,
  { signal, token }: IstekSecenekleri = {},
): Promise<TOut> {
  const response = await fetch(`${TABAN_URL}${yol}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...yetkiBasligi(token) },
    body: JSON.stringify(govde),
    signal,
  });
  return cevabiIsle<TOut>(response, Boolean(token));
}
export async function apiPatch<TIn, TOut>(
  yol: string,
  govde: TIn,
  { signal, token }: IstekSecenekleri = {},
): Promise<TOut> {
  const response = await fetch(`${TABAN_URL}${yol}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json', ...yetkiBasligi(token) },
    body: JSON.stringify(govde),
    signal,
  });
  return cevabiIsle<TOut>(response, Boolean(token));
}

export async function apiPut<TIn, TOut>(
  yol: string,
  govde: TIn,
  { signal, token }: IstekSecenekleri = {},
): Promise<TOut> {
  const response = await fetch(`${TABAN_URL}${yol}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json', ...yetkiBasligi(token) },
    body: JSON.stringify(govde),
    signal,
  });
  return cevabiIsle<TOut>(response, Boolean(token));
}
export async function apiDelete(
  yol: string,
  { signal, token }: IstekSecenekleri = {},
): Promise<void> {
  const response = await fetch(`${TABAN_URL}${yol}`, {
    method: 'DELETE',
    signal,
    headers: yetkiBasligi(token),
  });
  await cevabiIsle<void>(response, Boolean(token));
}
