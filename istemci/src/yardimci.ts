import { ApiHatasi } from './api/istemci.ts';

// 125050 -> "1.250,50 ₺"
export function tlBicimle(kurus: number): string {
  const mutlak = Math.abs(kurus);
  const tl = Math.floor(mutlak / 100).toLocaleString('tr-TR');
  const isaret = kurus < 0 ? '−' : '';
  return `${isaret}${tl},${String(mutlak % 100).padStart(2, '0')} ₺`;
}

// 125050 -> "1250,50" (form alanına geri yazmak için)
export function kurustanMetne(kurus: number): string {
  return `${Math.floor(kurus / 100)},${String(kurus % 100).padStart(2, '0')}`;
}

// "1250,5" ve "1.250,50" -> 125050; geçersiz girişte null döner.
// Kayan noktalı sayı kullanılmaz: lira ve kuruş ayrı ayrı tam sayıya çevrilir.
export function kurusaCevir(metin: string): number | null {
  const temiz = metin.trim();
  if (!/^(\d+|\d{1,3}(\.\d{3})+)(,\d{1,2})?$/.test(temiz)) return null;
  const [tl, kurus = ''] = temiz.replaceAll('.', '').split(',');
  const sonuc = Number(tl) * 100 + Number(kurus.padEnd(2, '0'));
  return Number.isSafeInteger(sonuc) ? sonuc : null;
}

export const TUTAR_HATASI = 'Geçerli bir tutar girin (ör. 1250,50).';

export function bugununTarihi(): string {
  const bugun = new Date();
  const ay = String(bugun.getMonth() + 1).padStart(2, '0');
  const gun = String(bugun.getDate()).padStart(2, '0');
  return `${bugun.getFullYear()}-${ay}-${gun}`;
}

export function buAy(): string {
  return bugununTarihi().slice(0, 7);
}

// Adresteki ?ay= değeri geçerliyse onu, değilse bu ayı döner.
export function gecerliAy(ay: string | null): string {
  return ay !== null && /^\d{4}-(0[1-9]|1[0-2])$/.test(ay) ? ay : buAy();
}

export function tarihBicimle(tarih: string): string {
  return new Date(`${tarih}T12:00:00`).toLocaleDateString('tr-TR', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
}

// Bütçe çubuğunun rengi: %80'den itibaren turuncu, %100'den itibaren kırmızı.
export function dolulukSinifi(yuzde: number): string {
  if (yuzde >= 100) return 'danger';
  return yuzde >= 80 ? 'warning' : '';
}

// Sunucunun { detail } gövdesinden kullanıcıya gösterilecek mesajı çıkarır.
export function hataMesaji(hata: unknown): string {
  if (!(hata instanceof ApiHatasi)) {
    return 'Sunucuya ulaşılamadı. Bağlantınızı kontrol edip yeniden deneyin.';
  }
  if (typeof hata.detail === 'string') return hata.detail;
  if (hata.status === 422) return 'Girilen bilgiler geçersiz. Alanları kontrol edin.';
  return 'İşlem tamamlanamadı. Yeniden deneyin.';
}
