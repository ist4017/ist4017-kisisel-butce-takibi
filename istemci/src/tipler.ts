export interface Kullanici { id: number; kullaniciAdi: string; rol: 'kullanici' | 'yonetici' }
export type HesapTuru = 'nakit' | 'banka' | 'kredi';
export type IslemTuru = 'gelir' | 'gider';
export interface Hesap { id: number; ad: string; tur: HesapTuru; acilisKurus: number; bakiyeKurus: number }
export interface Kategori { id: number; kullaniciId: number | null; ad: string; tur: IslemTuru; varsayilan: boolean }
export interface Islem { id: number; hesapId: number; kategoriId: number; kategoriAdi: string; tur: IslemTuru; tutarKurus: number; tarih: string; aciklama: string; hesapAdi: string }
export interface Butce { id: number; kategoriId: number; kategoriAdi: string; ay: string; sinirKurus: number; harcananKurus: number; yuzde: number }
export interface AylikKategori { kategoriId: number; kategoriAdi: string; harcananKurus: number; butceKurus: number | null; yuzde: number }
export interface AylikRapor { ay: string; toplamGelirKurus: number; toplamGiderKurus: number; netKurus: number; kategoriler: AylikKategori[] }
export interface YonetimOzeti { kullaniciSayisi: number; hesapSayisi: number; islemSayisi: number }
export interface YinelenenIslem { id: number; hesapId: number; kategoriId: number; kategoriAdi: string; hesapAdi: string; tutarKurus: number; aciklama: string; gun: number; baslangicAyi: string; aktif: boolean }
