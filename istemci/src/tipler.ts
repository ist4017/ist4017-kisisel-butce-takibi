// Sunucunun JSON cevaplarıyla birebir aynı tipler. Bütün tutarlar kuruştur.

export type HesapTuru = 'nakit' | 'banka' | 'kredi';
export type IslemTuru = 'gelir' | 'gider';

export interface Kullanici {
  id: number;
  kullaniciAdi: string;
  rol: 'kullanici' | 'yonetici';
}

export interface HesapGirdisi {
  ad: string;
  tur: HesapTuru;
  acilisKurus: number;
}

export interface Hesap extends HesapGirdisi {
  id: number;
  bakiyeKurus: number;
}

export interface KategoriGirdisi {
  ad: string;
  tur: IslemTuru;
}

export interface Kategori extends KategoriGirdisi {
  id: number;
  kullaniciId: number | null;
  varsayilan: boolean;
}

export interface IslemGirdisi {
  hesapId: number;
  kategoriId: number;
  tutarKurus: number;
  tarih: string;
  aciklama: string;
}

export interface Islem extends IslemGirdisi {
  id: number;
  kategoriAdi: string;
  hesapAdi: string;
  tur: IslemTuru;
}

export interface ButceGirdisi {
  kategoriId: number;
  ay: string;
  sinirKurus: number;
}

export interface Butce extends ButceGirdisi {
  id: number;
  kategoriAdi: string;
  harcananKurus: number;
  yuzde: number;
}

export interface AylikKategori {
  kategoriId: number;
  kategoriAdi: string;
  harcananKurus: number;
  butceKurus: number | null;
  yuzde: number;
}

export interface AylikRapor {
  ay: string;
  toplamGelirKurus: number;
  toplamGiderKurus: number;
  netKurus: number;
  kategoriler: AylikKategori[];
}

export interface YinelenenIslemGirdisi {
  hesapId: number;
  kategoriId: number;
  tutarKurus: number;
  aciklama: string;
  gun: number;
  baslangicAyi: string;
}

export interface YinelenenIslem extends YinelenenIslemGirdisi {
  id: number;
  kategoriAdi: string;
  hesapAdi: string;
  aktif: boolean;
}

export interface YonetimOzeti {
  kullaniciSayisi: number;
  hesapSayisi: number;
  islemSayisi: number;
}
