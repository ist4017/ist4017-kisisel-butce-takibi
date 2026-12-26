# Tehdit modeli

Bu belge üç soruya cevap verir: neyi koruyoruz, kim nasıl zarar verebilir, ne önlem aldık?
Son bölümde bilerek açık bıraktığımız riskler var.

## Neyi koruyoruz?

- Kullanıcıların hesap, işlem, bütçe ve tekrarlayan gider kayıtlarını
- Şifreleri ve oturum token'larını
- Token'ları imzalayan `SECRET_KEY` değerini

## Kimden koruyoruz?

- **Ziyaretçi:** hesabı yok, giriş ekranını ve API adresini biliyor.
- **Başka bir kullanıcı:** kendi geçerli token'ı var, başkasının verisini merak ediyor.
- **Yönetici:** kategorileri yönetir, ama kişisel harcamaları görmemesi gerekir.

## Tehditler ve önlemler

| Tehdit | Önlem | Kod | Test |
|---|---|---|---|
| Şifreyi deneyerek bulmak | IP başına 60 saniyede 5 giriş isteği; aşılırsa `429` ve `Retry-After` | `hiz_siniri.py` | `test_hiz_siniri_altinci_denemede_429` |
| Veritabanı dosyasının çalınması | Şifre yerine tuzlu bcrypt özeti saklanır; özet hiçbir cevapta dönmez | `guvenlik.py` | `test_kayit_normal_kullanici_olusturur` |
| Sahte ya da değiştirilmiş token | Token `SECRET_KEY` ile imzalıdır ve süresi dolar; geçersizse `401` | `bagimliliklar.py` | `test_bozuk_token_401` |
| Zayıf ya da örnek `SECRET_KEY` | 32 karakterden kısa ya da örnek değerle uygulama başlamaz | `ayarlar.py` | `test_kisa_anahtar_reddedilir` |
| Adresteki numarayı değiştirip başkasının kaydına ulaşmak | Servis, isteği yapanın kimliğiyle kurulur; yabancı kayıt `404` döner. `403` dönseydi kaydın var olduğu anlaşılırdı | `servis.py` | `test_yetki.py` |
| Başkasının hesabına işlem yazıp bakiyesini değiştirmek | Hesap ve kategorinin sahibi yazmadan önce denetlenir | `servis.py` | `test_baskasinin_hesabina_ya_da_kategorisine_islem_404` |
| Kayıt olurken kendini yönetici yapmak | `rol` girdi modelinde yoktur, gönderilse de yok sayılır | `modeller.py` | `test_kayitta_rol_gonderilse_de_yonetici_olunamaz` |
| Normal kullanıcının yönetim uç noktalarını çağırması | Rol sunucuda denetlenir; yetkisiz istek `403` alır | `rotalar/yonetim.py` | `test_normal_kullanici_yonetim_403` |
| Yöneticinin kişisel harcamaları görmesi | Özet yalnız toplam sayıları döner; işlem rotaları yöneticiye de `404` verir | `rotalar/yonetim.py` | `test_yonetici_kullanicinin_islemini_goremez` |
| SQL enjeksiyonu | Sorgular SQLAlchemy `select()` ile kurulur, değerler parametre olarak gider | `servis.py` | – |
| Açıklama alanına script yazmak (XSS) | React metni kaçışlayarak basar; `dangerouslySetInnerHTML` kullanılmaz | `istemci/src` | – |
| Sayfayı başka siteye gömüp tıklatmak | `X-Frame-Options: DENY`; ayrıca `nosniff`, `Referrer-Policy`, `Permissions-Policy` | `guvenlik_basliklari.py` | `test_guvenlik_basliklari_eklenir` |
| CSV'ye Excel'de çalışacak formül gizlemek | `=`, `+`, `-`, `@` ile başlayan metnin başına `'` eklenir | `servis.py` | `test_csv_disa_ve_ice_aktarma_metni_bozmaz` |
| Dev bir CSV ile sunucuyu yormak | En çok 5 MB ve 5000 satır; bir satır hatalıysa hiçbiri yazılmaz | `rotalar/islemler.py` | `test_csv_tek_hatali_satir_hepsini_durdurur` |
| Aynı anda gelen isteklerle çift kayıt | `BEGIN IMMEDIATE` yazmaları sıraya sokar, `UNIQUE` kısıtı son güvencedir | `veritabani.py` | `test_unique_kisiti_ayni_ayi_ikinci_kez_reddeder` |
| Hesap silindikten sonra veri kalması | `DELETE /auth/ben` bütün kişisel kayıtları `ON DELETE CASCADE` ile siler; eski token da geçmez | `orm_modeller.py` | `test_hesap_silinince_butun_kisisel_veri_silinir` |

## Kalan riskler

- **Token `localStorage`'da durur.** Sayfaya zararlı bir script sızarsa token okunabilir. `httpOnly`
  çerez bunu önlerdi, ama CSRF koruması da gerektirirdi; ders kapsamında tutmak için seçilmedi.
- **Çıkış yalnız tarayıcıdadır.** Çalınmış bir token, süresi dolana kadar (varsayılan 60 dakika) geçerli kalır.
- **Hız sınırı bellektedir ve IP'ye bakar.** Sunucu yeniden başlayınca sıfırlanır; aynı ağdaki
  kullanıcılar aynı sınırı paylaşır.
- **Kullanıcı adının var olduğu öğrenilebilir.** Alınmış bir adla kayıt `409` döner. Giriş ekranı
  yanlış ad ve yanlış şifre için aynı mesajı verir, ama olmayan adda bcrypt çalışmadığı için cevap daha hızlıdır.
- **Kayıtta hız sınırı yoktur.** Bir betik çok sayıda hesap açabilir; sınır yalnız girişe uygulanır.
- **HTTPS yoktur.** Compose kurulumu yerel demo içindir. İnternete açılacaksa nginx'e TLS eklenmelidir.
- **Veritabanı şifreli değildir ve yedeklenmez.** Dosyayı ele geçiren kişi harcamaları okuyabilir.
- **Yazı tipi Google Fonts'tan gelir.** Ziyaretçinin IP adresi Google'a ulaşır; erişilemezse sistem yazı tipi kullanılır.
