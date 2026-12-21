export function tlBicimle(kurus: number): string {
  const absolute = Math.abs(Math.trunc(kurus));
  const whole = Math.floor(absolute / 100);
  const fraction = String(absolute % 100).padStart(2, '0');
  const sign = kurus < 0 ? '−' : '';
  return `${sign}${new Intl.NumberFormat('tr-TR').format(whole)},${fraction} ₺`;
}

export function tlMetnindenKurusa(value: string, allowZero = false): number {
  const trimmed = value.trim().replace(/\s/g, '').replace(/₺/g, '');
  if (!/^(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d{1,2})?$/.test(trimmed)) {
    throw new Error('Tutarı 12,50 biçiminde girin.');
  }
  const [whole, fraction = ''] = trimmed.replace(/\./g, '').split(',');
  const cents = Number(whole) * 100 + Number(fraction.padEnd(2, '0'));
  if (!Number.isSafeInteger(cents) || cents < 0 || (!allowZero && cents === 0)) {
    throw new Error(allowZero ? 'Geçerli bir tutar girin.' : 'Tutar sıfırdan büyük olmalı.');
  }
  return cents;
}

export function bugununTarihi(): string {
  const today = new Date();
  return `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;
}

export function buAy(): string {
  const today = new Date();
  return `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}`;
}

export function apiMesaji(error: unknown, fallback = 'İşlem tamamlanamadı. Yeniden deneyin.'): string {
  if (error && typeof error === 'object' && 'detail' in error) {
    const detail = (error as { detail: unknown }).detail;
    if (detail && typeof detail === 'object' && 'detail' in detail) return String((detail as { detail: unknown }).detail);
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) return detail.map(item => item && typeof item === 'object' && 'msg' in item ? String((item as { msg: unknown }).msg) : '').filter(Boolean).join(' ');
  }
  return error instanceof Error ? error.message : fallback;
}

export function tarihTR(value: string): string {
  return new Intl.DateTimeFormat('tr-TR', { day: '2-digit', month: 'short', year: 'numeric' }).format(new Date(`${value}T12:00:00`));
}
