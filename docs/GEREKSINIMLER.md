# Gereksinim Dokümanı

Bu doküman sistemin **ne yapması gerektiğini** tanımlar. Kod silinse bile bu doküman,
[TASARIM.md](TASARIM.md) (sınıflar, imzalar, kalıplar) ve `tests/` klasöründeki testler
birlikte projeyi aynı davranışla yeniden kurmaya yeter. Kurallardaki her sayı ve metin
testlerde doğrulanır.

Yazım kuralı: Bu dokümanda tutarlar okunaklılık için `1045,00 TL` diye yazılabilir;
**program çıktısında tutarlar `str(Decimal)` biçimindedir, yani noktalıdır: `1045.00 TL`.**
Ters tırnak içindeki metinler programın birebir yazdığı metinlerdir. Bunların dışındaki
satır düzeni (sütun hizaları, liste satırlarının biçimi) serbesttir; testler yalnızca
ters tırnakla verilen parçaları denetler.

## 1. Amaç ve kapsam

Konser, tiyatro ve konferans etkinlikleri için bilet satan bir **gişe uygulaması**.
Görevli; etkinlikleri listeler, salonun koltuk haritasını görür, koltuk tutar veya bırakır,
tarife ve ekstra hizmet seçerek bilet satar, satışı iptal eder ve satış raporu alır.

- Tek kullanıcılı, menülü komut satırı uygulamasıdır.
- Veriler bellekte tutulur; program kapanınca satışlar silinir (kalıcı kayıt kapsam dışıdır).
- Python 3.9+ ve yalnızca standart kütüphane kullanılır.

## 2. Kavramlar

| Kavram | Tanım |
| --- | --- |
| Salon | Bloklardan oluşan ağaç: Salon → Blok → Sıra → Koltuk. Salon, blok ve sıra `KoltukGrubu` nesneleridir; `tur` alanı sırasıyla `"Salon"`, `"Blok"`, `"Sıra"`. |
| Blok adı | Tek harf veya kısa ad, örn. `A`. Haritada `Blok A` diye yazılır. |
| Sıra adı | `Blok-SıraNo`, örn. `A-2`. Sıra numarası 1'den başlar. |
| Koltuk kodu | `Blok-Sıra-Numara`, örn. `B-1-3`. Gişe işlemlerinde kodlar büyük/küçük harf ve baştaki/sondaki boşluk duyarsızdır. |
| Koltuk kategorisi | `standart` veya `vip`. Bir blok VIP ise içindeki bütün koltuklar `vip`'tir. |
| Koltuk durumu | `Boş`, `Tutuldu`, `Satıldı` (`Koltuk.durum_adi`). |
| Taban fiyat | Etkinliğin tanımlandığı temel fiyat (TL). |
| Tür fiyatı | Etkinlik türünün kuralı uygulanmış, indirimsiz fiyat. |
| Tarife | Tür fiyatına uygulanan indirim kuralı (kod: `standart`, `ogrenci`, `erken`, `kurumsal`). |
| Ekstra hizmet | Bilete eklenen ücretli hizmet (kod: `vip`, `otopark`, `sigorta`). |
| Satış | Numaralı satış kaydı (`Satis`): `no`, `etkinlik`, `koltuk`, `bilet`, `tutar`, `tarife` (tarifenin **adı**, örn. `"Erken kayıt"`), `ekstralar` (ekstra **kodları** listesi, örn. `["vip", "sigorta"]`), `iptal_edildi`, `odeme` (alınan ödemenin kaydı), `odeme_kodu` (ödeme yönteminin kodu). |
| Ödeme yöntemi | Kod → yöntem: `nakit` (Nakit), `kart` (Kredi kartı, KartPos sanal POS), `cuzdan` (Dijital cüzdan). |
| Ödeme kaydı | `OdemeKaydi`: `yontem` (ad), `tutar`, `referans` (`NAKIT-0001`, `KP-000001`, `CZ-00001` …), `iade_edildi`. |
| İşlem | Menüden yapılan ve geri alınabilen gişe işlemi: satın alma, koltuk tutma, koltuk bırakma, satış iptali. |

## 3. İş kuralları

### K1. Koltuk durumları

Her koltuk `Boş` başlar. İzin verilen geçişler:

| Durum \ İşlem | `tut()` | `sat()` | `birak()` | `iptal_et()` | `musait_mi()` | `satilabilir_mi()` |
| --- | --- | --- | --- | --- | --- | --- |
| **Boş** | → Tutuldu | → Satıldı | hata | hata | True | True |
| **Tutuldu** | hata | → Satıldı | → Boş | hata | False | True |
| **Satıldı** | hata | hata | hata | → Boş | False | False |

"hata" = `GecersizIslemHatasi`. Mesajlar (`{kod}` koltuk kodu):

| Durum | İşlem | Mesaj |
| --- | --- | --- |
| Boş | birak | `{kod}: boş koltuk bırakılamaz, zaten tutulmamış.` |
| Boş | iptal_et | `{kod}: boş koltuğun iptal edilecek satışı yok.` |
| Tutuldu | tut | `{kod}: koltuk zaten tutulmuş.` |
| Tutuldu | iptal_et | `{kod}: tutulan koltuk henüz satılmadı; iptal yerine bırakın.` |
| Satıldı | tut | `{kod}: satılmış koltuk tutulamaz.` |
| Satıldı | sat | `{kod}: koltuk zaten satılmış.` |
| Satıldı | birak | `{kod}: satılmış koltuk bırakılamaz; iptal edin.` |

### K2. Salon

- Kapasite ve boş koltuk sayısı salon, blok, sıra ve tek koltuk için aynı yöntemle sorulur;
  üst seviye, alt seviyelerin toplamıdır. Tek koltuğun kapasitesi 1, `Boş` ise boş sayısı 1'dir.
- "Boş" sayılan koltuk yalnızca `Boş` durumundakidir (tutulan koltuk boş sayılmaz).
- Gruba sonradan bileşen eklenebilir (`ekle`) ve çıkarılabilir (`cikar`). `cikar` yalnızca
  doğrudan çocuklar için geçerlidir; olmayan bileşen için `ValueError` verir (listeden silme).
- Bir grup kendi içine (doğrudan veya alt gruplarının içine) eklenemez:
  `{grup}: bir grup kendi içine eklenemez.` Aynı bileşen bir gruba iki kez eklenemez:
  `{grup}: {bileşen} zaten bu grupta.` (ikisi de `GecersizIslemHatasi`). Tekrar denetimi
yalnızca doğrudan çocuklara bakar; kendi içine ekleme denetimi bütün alt ağaca bakar.
- `KoltukGrubu.koltuk_bul(kod)` koltuk yoksa **`None`** döndürür; gişe bunu `BulunamadiHatasi`'na çevirir (K10).
- `salon_olustur(ad, {blok: (sıra_sayısı, sıra_başına_koltuk)}, vip_bloklar)` ağacı kurar
  (blok sırası sözlük sırasıdır).
- Metin gösterimleri: `str(KoltukGrubu)` = `{tur}({ad}, {boş}/{kapasite} boş)`, örn.
  `Salon(Kültür Merkezi, 49/52 boş)`; `str(Koltuk)` = `Koltuk({kod}, {durum})`, örn. `Koltuk(A-5-8, Tutuldu)`.

### K3. Tür fiyatı (etkinlik türüne göre)

| Tür | Kural |
| --- | --- |
| Konser | VIP koltuk: taban × 2,0. Standart koltuk: taban. |
| Tiyatro | Sıra no ≤ 3: taban × 1,25. Diğer sıralar: taban. |
| Konferans | Her koltuk taban fiyat. |

Bilet açıklamaları (`aciklama()`):
- Konser: `Konser: {etkinlik} | Koltuk {kod} ({kategori})`
- Tiyatro: `Tiyatro: {etkinlik} | Koltuk {kod} (sıra {sıra_no})`
- Konferans: `Konferans: {etkinlik} | Koltuk {kod} | Katılım sertifikası dahil`

### K4. Tarifeler (tür fiyatına uygulanır)

Tablo sırası menüdeki sıradır (menü no = sıra).

| Menü no | Kod | Ad (`strateji.ad`, `Satis.tarife`) | Menüde görünen | Kural |
| --- | --- | --- | --- | --- |
| 1 | `standart` | `Standart` | `Standart` | İndirim yok. Tarife verilmezse varsayılan budur. |
| 2 | `ogrenci` | `Öğrenci` | `Öğrenci (%30 indirim)` | %30 indirim. |
| 3 | `erken` | `Erken kayıt` | `Erken kayıt (30+ gün kala %20 indirim)` | Etkinliğe **en az 30 gün** kaldıysa %20 indirim; daha azsa indirim yok. |
| 4 | `kurumsal` | `Kurumsal` | `Kurumsal (%15 indirim)` | %15 indirim. |

Tarife bir biletin üzerinde sonradan değiştirilebilir (`bilet.fiyat_stratejisi = ...`); fiyat yeni tarifeye göre hesaplanır.

### K5. Ekstra hizmetler (tarifeden sonra eklenir, indirime girmez)

| Menü no | Kod | Menüde görünen | Açıklamaya eklenen | Ücret |
| --- | --- | --- | --- | --- |
| 1 | `vip` | `VIP giriş (+150 TL)` | ` + VIP giriş` | +150 TL |
| 2 | `otopark` | `Otopark (+75 TL)` | ` + Otopark` | +75 TL |
| 3 | `sigorta` | `İptal sigortası (+%10)` | ` + İptal sigortası` | Sardığı tutarın %10'u |

- Ekstralar seçildiği **sırayla** eklenir; aynı ekstra birden fazla eklenebilir.
- Sıra sigorta ücretini değiştirir: `sigorta` en sonda ise önceki ekstraları da sigortalar.
  Örnek (500 TL bilet): `vip, sigorta` → (500 + 150) × 1,10 = 715; `sigorta, vip` → 500 × 1,10 + 150 = 700.
- Çok sayıda ekstra iç içe eklendiğinde de hesap hızlıdır (her katman içteki fiyatı bir kez sorar).

### K6. Fiyat hesabı ve yuvarlama

`fiyat = yuvarla( tarife( tür_fiyatı ) )`, sonra her ekstra için
`fiyat = yuvarla( iç_fiyat + ekstra_ücreti(iç_fiyat) )`. Sigorta ücreti ayrıca yuvarlanmaz;
yalnızca toplam yuvarlanır. Tutarlar `Decimal` ile hesaplanır; `yuvarla` iki basamağa,
yarımlar yukarı (ROUND_HALF_UP).

### K7. Satış

- Satış yalnızca `Boş` veya `Tutuldu` koltuğa yapılır; sonunda koltuk `Satıldı` olur.
- Etkinlik tarihi geçmişse (`kalan_gun < 0`) satış yapılmaz:
  `{etkinlik} etkinliği geçmişte kaldı; bilet satılamaz.` (`GecersizIslemHatasi`).
- `satin_al` sırası: etkinlik → koltuk → etkinlik tarihi → tarife → ekstralar → ödeme yöntemi
  kodu → **ödeme alınır** (teklif tutarı kadar) → satış (`bilet_sat`, koltuk durumu). İlk başarısız
  adımın hatası fırlatılır (K11).
- `fiyat_teklifi` tarih ve satılabilirlik denetimi yapmaz; satılmış koltuk uyarısını
  (`koltuk satılamaz (durum: …)`) arayüz, tarife sormadan önce verir.
- Satış numaraları 1'den başlar, her başarılı satışta 1 artar; iptal numarayı geri vermez.
- Tarife veya ekstra kodu geçersizse (`GecersizSecimHatasi`) **koltuk satılmaz, kayıt oluşmaz.**
- Satılmış koltuğa satış `GecersizIslemHatasi` verir, kayıt oluşmaz.
- Satışın **tutarı satış anında sabitlenir** (`Satis.tutar`); fiyat kuralları sonradan değişse de geçmiş satış ve rapor değişmez.
- **Fiyat teklifi** satış yapmadan aynı fiyatı hesaplar; koltuğun durumunu değiştirmez.

### K8. İptal

- Satış iptal edilince önce ödeme **aynı yöntemle iade edilir** (iade başarısız olursa koltuk
  satılmış kalır), sonra koltuk `Boş` olur, kayıt `iptal_edildi = True` işaretlenir.
- İptal edilmiş bir satış `satis_geri_yukle(no)` ile **aynı numarayla** yeniden geçerli yapılabilir
  (Command'ın iptali geri alması bunu kullanır): ödeme aynı yöntemle ve aynı tutarla yeniden
  alınır, koltuk `Satıldı` olur. Satış iptal edilmemişse `{no} numaralı satış iptal edilmemiş.`;
  koltuk bu arada başkasına satıldıysa alınan ödeme iade edilir ve koltuğun durum hatası verilir.
- İptal edilmiş satış tekrar iptal edilemez: `{no} numaralı satış zaten iptal edilmiş.` (`GecersizIslemHatasi`).
- İptal edilen koltuk yeniden satılabilir.

### K9. Rapor

- Toplam ciro ve etkinlik özeti yalnızca **geçerli** (iptal edilmemiş) satışları sayar.
- Etkinlik özeti her etkinlik için `(etkinlik, bilet sayısı, ciro)` verir, etkinlik sırasıyla.
- Satış listesi istenirse iptal edilenleri de gösterir.

### K13. Koltukları gezme ve yan yana boş koltuk (Iterator)

- Salon dört sırayla gezilebilir (`olustur_iterator(sira)`):
  `sira` ağaçtaki ekleniş sırası (A-1-1, A-1-2, …, A-2-1, …, B-1-1);
  `sahne` önce bütün blokların 1. sıraları, sonra 2. sıraları (aynı sıra numarasında blok ve
  koltuk sırası korunur); `bos` ve `bos_sahne` aynı sıralarla yalnızca satışa açık (`Boş`)
  koltuklar. Başka bir anahtar: `'{sira}' diye bir gezinme sırası yok.` (`GecersizIslemHatasi`).
- `for koltuk in salon` `sira` sırasıyla gezer; iterator bitince `StopIteration` verir,
  `basa_don()` ile baştan başlar; iki iterator birbirinden bağımsız ilerler. Menü 13 dört
  sıranın her biriyle koltukları listeler.
- **Yan yana boş koltuk** (`yan_yana_bos_bul(etkinlik_kodu, adet)`): koltuklar `bos_sahne`
  sırasıyla gezilir; aynı sırada (kodun `Blok-Sıra` kısmı aynı) ve numarası bir öncekinin bir
  fazlası olan koltuklar bir grup sayılır, dolu veya tutulmuş koltuk grubu böler. İlk
  `adet` kişilik grup döner, yani sahneye en yakın uygun grup. Grup bir sıranın sonunu aşmaz.
- `adet` 1'den küçükse: `Koltuk sayısı en az 1 olmalı.` (`GecersizIslemHatasi`).
  Uygun grup yoksa: `{etkinlik}: yan yana {adet} boş koltuk yok.` (`BulunamadiHatasi`).
- Örnek: boş K1 salonunda 3 kişi → `A-1-1, A-1-2, A-1-3`; A-1-3 satılmışsa → `A-1-4, A-1-5, A-1-6`.

### K14. Raporu dosyaya aktarma (Template Method)

- Rapor üç biçimde üretilir; hepsi aynı adım sırasını izler: başlık → her satış için bir
  satır → (varsa) etkinlik özeti → toplam. Toplam yalnızca **geçerli** satışları sayar (K9).
- **Düz metin** (`.txt`): iptaller dahil bütün satışlar (durum `Geçerli` / `İPTAL`, ödeme
  yöntemi), satış yoksa `Henüz satış yok.`, `Etkinlik bazında:` özeti, `Toplam ciro: {tutar} TL`.
  Menü 7'deki ekran raporu bu biçimin aynısıdır.
- **CSV** (`.csv`): başlık satırı `no,etkinlik_kodu,etkinlik,koltuk,tarife,ekstralar,tutar,odeme,durum`;
  ekstralar `+` ile birleşir (`vip+otopark`), tutar noktalı ondalık, durum `gecerli`/`iptal`;
  virgül içeren alanlar tırnak içine alınır; son satır `TOPLAM,,,{bilet sayısı},,,{ciro},,`.
  Dosya BOM'lu UTF-8 (`utf-8-sig`) yazılır, Excel Türkçe karakterleri doğru gösterir.
- **Markdown** (`.md`): `# Satış raporu` başlığı ve tablo; **iptal edilen satışlar gösterilmez**;
  son satır `**Toplam:** {bilet sayısı} bilet, {ciro} TL`.

### K11. Ödeme (Adapter)

- Gişe ödemeyi yalnızca `OdemeYontemi` arayüzüyle alır (`odeme_al`) ve iade eder (`iade_et`).
  Gişeye ödeme yöntemi verilmezse yalnızca `nakit` kabul edilir; örnek gişede sırasıyla `nakit`,
  `kart`, `cuzdan` vardır.
- Ödeme reddedilirse (`OdemeReddedildiHatasi`) **koltuk satılmaz, kayıt oluşmaz.** Mesajlar:
  `Ödeme reddedildi (Kredi kartı): kart işlem limiti aşıldı.`, `Ödeme reddedildi (Dijital cüzdan): cüzdan bakiyesi yetersiz.`
- Ödeme alındıktan sonra koltuk satılamazsa (ör. zaten satılmış) ödeme aynı yöntemle **iade edilir**
  ve koltuğun durum hatası fırlatılır.
- Kart sağlayıcısı (`KartPosClient`) tutarı kuruş alır: 1045.00 TL → 104500. İşlem üst sınırı
  varsayılan 20.000 TL'dir (`limit_minor = 2_000_000`); örnek gişede 1.200 TL'dir
  (`limit_minor = 120_000`), bu yüzden ör. K1 B-1-1 + VIP giriş + otopark + sigorta (1347.50 TL)
  kartla reddedilir. Cüzdan (`DijitalCuzdanApi`) müşteri
  bakiyesinden düşer; örnek gişede bakiye 3000.00 TL'dir; iade bakiyeyi geri yükler.
- Bir ödeme kaydı yalnızca bir kez iade edilebilir: `{referans} numaralı ödeme zaten iade edilmiş.`

### K12. Geri al, yinele, işlem geçmişi (Command)

- Menüden yapılan satın alma, koltuk tutma, koltuk bırakma ve satış iptali komut olarak çalışır
  ve başarılıysa işlem geçmişine yazılır. **Başarısız işlem geçmişe yazılmaz.**
- **Geri al** en son yapılan işlemin tersini yapar:

  | İşlem | Geri alınınca |
  | --- | --- |
  | Satın alma | Satış iptal edilir, ödeme iade edilir; koltuk satıştan önce `Tutuldu` ise yeniden tutulur, değilse `Boş` olur. |
  | Koltuk tutma | Koltuk bırakılır. |
  | Koltuk bırakma | Koltuk yeniden tutulur. |
  | Satış iptali | Aynı satış aynı numarayla geri gelir, ödeme yeniden alınır (K8). |

- Geri alma başarısız olursa (ör. ödeme reddedildi) işlem geçmişte kalır.
- **Yinele** en son geri alınan işlemi yeniden çalıştırır. Satın almanın yinelenmesi **aynı satışı
  aynı numarayla** geri getirir ve ödemeyi yeniden alır (`satis_geri_yukle`); böylece o satışa
  bağlı sonraki işlemler (ör. iptali) de yinelenebilir. Yeni bir işlem yapılınca yinelenebilir
  işlemler silinir.
- İşlem geçmişi menüsünde yapılan işlem yoksa ama yinelenebilir işlem varsa başlığın altında `  (boş)` yazar.
- Geçmiş boşken: `Geri alınacak işlem yok.`; yinelenecek işlem yokken: `Yinelenecek işlem yok.`
  (ikisi de `GecersizIslemHatasi`).
- İşlem açıklamaları: `Satın alma: satış {no}, {etkinlik adı} {koltuk}, {tutar} TL ({ödeme yöntemi})`,
  `Koltuk tutma: {etkinlik kodu} {koltuk}`, `Koltuk bırakma: {etkinlik kodu} {koltuk}`,
  `Satış iptali: satış {no}`.

### K10. Hatalar

Hepsi `BiletSistemiHatasi`'ndan türer. Mesajlarda `{kod}` kullanıcının yazdığı kodun
baştaki/sondaki boşlukları silinmiş, harfleri **değiştirilmemiş** hâlidir; `{etkinlik}` etkinlik
adıdır (`Etkinlik.ad`).

| Hata | Mesaj | Ne zaman |
| --- | --- | --- |
| `GecersizIslemHatasi` | K1, K2, K7, K8'deki mesajlar | Durumda yapılamayan işlem, geçersiz ağaç ekleme, geçmiş etkinlik, ikinci iptal |
| `BulunamadiHatasi` | `'{kod}' kodlu etkinlik yok.` | Olmayan etkinlik kodu |
| `BulunamadiHatasi` | `{etkinlik} salonunda '{kod}' kodlu koltuk yok.` | Olmayan koltuk kodu (gişe) |
| `BulunamadiHatasi` | `{no} numaralı satış yok.` | Olmayan satış no |
| `GecersizSecimHatasi` | `'{kod}' diye bir tarife yok.` | Tanımsız tarife kodu |
| `GecersizSecimHatasi` | `'{kod}' diye bir ekstra hizmet yok.` | Tanımsız ekstra kodu |
| `GecersizSecimHatasi` | `'{kod}' diye bir ödeme yöntemi yok.` | Tanımsız ödeme yöntemi kodu |
| `OdemeReddedildiHatasi` | K11'deki mesajlar | Sağlayıcı ödemeyi reddetti |
| `GecersizIslemHatasi` | K11, K12'deki mesajlar | İkinci iade, boş geçmişte geri al / yinele |
| `GecersizSecimHatasi` | Bölüm 5'teki menü mesajları | Menüde geçersiz numara |
| `GecersizIslemHatasi`, `BulunamadiHatasi` | K13'teki mesajlar | Bilinmeyen gezinme sırası, geçersiz kişi sayısı, yan yana yer yok |

## 4. Örnek veri (`ornek_gise(bugun)`)

| Kod | Tür | Ad | Tarih | Salon | Bloklar | Taban |
| --- | --- | --- | --- | --- | --- | --- |
| K1 | Konser | Rock Gecesi | bugün + 45 gün | Açıkhava Sahnesi | A: 4 sıra × 10 (standart), B: 2 × 8 (VIP) — 56 koltuk | 500 TL |
| T1 | Tiyatro | Hamlet | bugün + 20 gün | Şehir Tiyatrosu | P: 6 × 8 — 48 koltuk | 300 TL |
| F1 | Konferans | Yazılım Mimarisi Zirvesi | bugün + 60 gün | Kongre Salonu | A: 5 × 10 — 50 koltuk | 200 TL |

`Etkinlik.tur` tam olarak `"Konser"`, `"Tiyatro"` veya `"Konferans"`tır.
Tarihler `bugun`e göre verildiği için erken kayıt indirimi konser ve konferansta geçerli,
tiyatroda geçersizdir. `bugun` verilmezse sistem tarihi kullanılır.

## 5. Kullanıcı arayüzü

`python3 main.py` önce `Etkinlik Bilet Satış ve Rezervasyon Sistemi` yazar, sonra menüyü gösterir:

```
========= BİLET GİŞESİ =========
1) Etkinlikleri listele
2) Salon ve koltuk haritası
3) Bilet satın al
4) Koltuk tut
5) Tutulan koltuğu bırak
6) Satış iptal et
7) Satışlar ve rapor
8) Son işlemi geri al
9) Yinele
10) İşlem geçmişi
11) Yan yana boş koltuk bul
12) Raporu dosyaya aktar
13) Koltukları sırayla listele
0) Çıkış
================================
Seçiminiz:
```

| No | İşlem | Sorular (sırasıyla) | Başarı çıktısı |
| --- | --- | --- | --- |
| 1 | Etkinlikleri listele | — | Her etkinlik için kod, tür, ad, tarih (ISO), kalan gün, `boş/kapasite` |
| 2 | Salon ve koltuk haritası | `Etkinlik kodu (ör. K1): ` | `{ad} ({tür})` satırı ve koltuk haritası |
| 3 | Bilet satın al | `Etkinlik kodu (ör. K1): ` → (harita) → `Koltuk kodu (ör. A-1-5): ` → tarife listesi, `Tarife no: ` → ekstra listesi, `Ekstra no(lar): ` (virgülle; boş = yok) → teklif → ödeme listesi (`1) Nakit`, `2) Kredi kartı`, `3) Dijital cüzdan`), `Ödeme yöntemi no: ` → `Onaylıyor musunuz? (E/H): ` | Teklif: `Bilet : {açıklama}` ve `Tutar : {tutar} TL`; onaydan sonra `Satış tamamlandı. Satış no: {no}  Tutar: {tutar} TL  Ödeme: {yöntem} ({referans})` |
| 4 | Koltuk tut | `Etkinlik kodu (ör. K1): `, `Koltuk kodu: ` | `{kod} koltuğu tutuldu.` |
| 5 | Tutulan koltuğu bırak | `Etkinlik kodu (ör. K1): `, `Koltuk kodu: ` | `{kod} koltuğu bırakıldı, yeniden satışta.` |
| 6 | Satış iptal et | `İptal edilecek satış no: ` | `{no} numaralı satış iptal edildi, {kod} koltuğu yeniden satışta.` ve ödeme varsa `Ödeme iade edildi: {yöntem} ({referans}), {tutar} TL` |
| 7 | Satışlar ve rapor | — | K14'teki düz metin rapor: satış yoksa `Henüz satış yok.`; varsa her satış (iptaller dahil; ödeme yöntemi; durum `Geçerli` / `İPTAL`); `Etkinlik bazında:` özeti; `Toplam ciro: {tutar} TL` |
| 8 | Son işlemi geri al | — | `Geri alındı: {işlem açıklaması}` (K12) |
| 9 | Yinele | — | `Yinelendi: {işlem açıklaması}` |
| 10 | İşlem geçmişi | — | Geçmiş boşsa `Henüz işlem yok.`; değilse `İşlem geçmişi (en son yapılan en altta):` ve numaralı açıklamalar; geri alınmış işlem varsa `Geri alınanlar (yinelenebilir):` ve altında `  - {açıklama}` satırları |
| 11 | Yan yana boş koltuk bul | `Etkinlik kodu (ör. K1): `, `Kaç kişilik koltuk aranıyor?: ` → `Bu koltuklar tutulsun mu? (E/H): ` | `Sahneye en yakın yan yana {adet} boş koltuk: {kod}, {kod}, …`; `E` ise her koltuk ayrı bir tutma işlemiyle (K12, geri alınabilir) tutulur ve `{adet} koltuk tutuldu. Her biri 'Son işlemi geri al' ile tek tek bırakılabilir.` yazılır; başka cevapta koltuk tutulmaz |
| 12 | Raporu dosyaya aktar | biçim listesi (`1) Düz metin (.txt)`, `2) CSV - Excel (.csv)`, `3) Markdown, iptaller hariç (.md)`), `Rapor biçimi no: ` → `Dosya adı (boş bırakılırsa satis_raporu.{uzantı}): ` | Dosya rapor klasörüne (varsayılan: programın çalıştırıldığı klasör) yazılır. Aynı adda dosya varsa `{ad} zaten var. Üzerine yazılsın mı? (E/H): ` sorulur; `E` dışında `Rapor kaydedilmedi.` yazılır ve dosyaya dokunulmaz. Başarıda `Rapor kaydedildi: {dosya adı} ({satır sayısı} satır)`, `Klasör: {klasör}`, `İlk satırlar:` ve dosyanın ilk dört dolu satırı |
| 13 | Koltukları sırayla listele | `Etkinlik kodu (ör. K1): ` → gezinme sırası listesi (`1) Sıra sıra (blok blok)`, `2) Sahneye en yakından başlayarak`, `3) Yalnızca boş koltuklar (sıra sıra)`, `4) Yalnızca boş koltuklar (sahneye en yakından)`), `Gezinme sırası no: ` | `{etkinlik} - {sıra açıklaması}: {sayı} koltuk` ve koltuk kodları, satır başına 10 tane, K13'teki sırayla |
| 0 | Çıkış | — | `Güle güle!` |

Satın almada koltuk satılamaz durumdaysa (`Satıldı`) teklif verilmez, tarife sorulmaz:
`{kod}: koltuk satılamaz (durum: Satıldı).` (`GecersizIslemHatasi`). Onay cevabı büyük/küçük
harf duyarsızdır; `E` dışındaki her cevapta `Satın alma iptal edildi.` yazılır, satış yapılmaz.

**Hatalı girişler.** Her hatalı giriş `Hata: {mesaj}` olarak yazılır, **o işlem sona erer ve
ana menüye dönülür** (soru tekrar sorulmaz, program çökmez). Menü mesajları:

| Durum | Yazılan |
| --- | --- |
| Menüde 0-13 dışı seçim | `Geçersiz seçim, 0-13 arası bir sayı girin.` (`Hata:` öneki yok) |
| Gezinme sırası numarası 1-4 dışı veya sayı değil | `Hata: 1-4 arası bir gezinme sırası numarası girin.` |
| Kişi sayısı sayı değil (menü 11) | `Hata: Kişi sayısı bir sayı olmalı.` |
| Rapor biçimi numarası 1-3 dışı veya sayı değil | `Hata: 1-3 arası bir rapor biçimi numarası girin.` |
| Dosya adında klasör var (ör. `../r.txt`) veya ad `.` / `..` | `Hata: Dosya adı klasör içermemeli (ör. rapor.csv).` (dosya yazılmaz) |
| Dosya adı var olan bir klasörün adı | `Hata: '{ad}' bir klasör; başka bir dosya adı girin.` |
| Dosya yazılamıyor (klasör yok, izin yok, geçersiz ad) | `Hata: Dosya yazılamadı: {işletim sisteminin mesajı}` |
| Ödeme yöntemi numarası 1-3 dışı veya sayı değil | `Hata: 1-3 arası bir ödeme yöntemi numarası girin.` |
| Tarife numarası 1-4 dışı veya sayı değil | `Hata: 1-4 arası bir tarife numarası girin.` |
| Ekstra numarası 1-3 dışı veya sayı değil | `Hata: '{parça}' geçerli bir ekstra numarası değil.` |
| Satış no sayı değil | `Hata: Satış numarası bir sayı olmalı.` |

"Sayı" yalnızca ASCII rakamlardır (`0-9`); `²` gibi karakterler sayı sayılmaz.
Girdi bittiğinde (EOF) veya Ctrl-C'de program `Güle güle!` yazıp çıkar.

**Koltuk haritası** (`koltuk_haritasi(salon)`), örnek (`.` boş, `T` tutuldu, `X` satıldı):

```
Kongre Salonu  |  boş 49 / 50
Simgeler: . boş   T tutuldu   X satıldı

Blok A (standart)  boş 49 / 50
         1  2  3  4  5  6  7  8  9 10
  A-1    .  .  .  .  T  .  .  .  .  .
  A-2    .  .  .  .  .  .  .  .  .  .
```

Her sıra satırı sıra adıyla başlar ve ardından yalnızca simgeler gelir. Blok başlığındaki
kategori bloğun ilk koltuğunun kategorisidir.

### Demo modları

`python3 main.py --demo` menüyü `ornek_gise()` ile şu cevaplarla çalıştırır
(`KULLANICI_SENARYOSU`): listele; K1 haritası; **K1 B-1-3** erken kayıt + VIP giriş + sigorta,
kredi kartı (1045.00, satış 1, `KP-000001`); **T1 P-2-4** öğrenci, nakit (262.50, satış 2); F1 A-1-5
tut; **F1 A-1-5** kurumsal + otopark, dijital cüzdan (245.00, satış 3); K1 B-1-3 tutmayı dene →
`Hata: B-1-3: satılmış koltuk tutulamaz.`; satış 1'i iptal et (kart ödemesi iade edilir); rapor
(`Toplam ciro: 507.50 TL`); `8` geri al (`Geri alındı: Satış iptali: satış 1`); `10` işlem geçmişi;
`9` yinele (`Yinelendi: Satış iptali: satış 1`); `11` K1 3 kişi, `E`
(`Sahneye en yakın yan yana 3 boş koltuk: A-1-1, A-1-2, A-1-3`, üçü tutulur); `13` K1, boş
koltuklar sahneye en yakından (`... : 53 koltuk`); `12` Markdown,
varsayılan ad (`Rapor kaydedildi: satis_raporu.md`; demo raporu geçici bir klasöre yazar ve
sonunda siler); K1 haritası; `0`.
Cevaplar `senaryo_girdisi` ile soruyla birlikte ekrana yazılır (`Seçiminiz: 1`).

`python3 main.py --kaliplar` dokuz kalıbı doğrudan sınıflarıyla gösterir:
1. `salon_olustur("Kültür Merkezi", {"A": (5, 8), "B": (2, 6)}, vip_bloklar=["B"])` (52 koltuk) yazdırılır.
2. `KonserOlusturucu("Rock Gecesi", Decimal("500"))` ile A-3-4 standart (500.00), A-3-5 öğrenci (350.00), B-1-1 erken kayıt 45 gün (800.00) satılır.
3. `TiyatroOlusturucu("Hamlet", Decimal("300"))` ile A-1-1 kurumsal satılır (300 × 1,25 × 0,85 = 318.75).
4. A-3-4 bileti `IptalSigortasi(Otopark(VipGiris(bilet)))` ile sarılır: `Toplam: 797.50 TL`.
5. A-5-8 tutulup bırakılır; satılmış A-3-4'e tekrar satış denenir (hata yazdırılır); A-3-4 iptal edilir.
6. Son durum: `Salon(Kültür Merkezi, 49/52 boş)`.
7. Adapter: `KartPosClient.charge(50000, "TRY", ...)` ham sonucu (sözlük), ardından kart ve cüzdan
   adaptörleriyle `odeme_al(500.00)` ve `iade_et` (`KP-000001`, `CZ-00001`, iade edildi: True).
8. Command: yeni bir `ornek_gise()` üzerinde F1 A-1-5 tutma ve kartla satın alma komutları;
   `geri_al()` (koltuk yeniden `Tutuldu`, ödeme iade), `yinele()` (aynı satış 1 geri gelir) ve geçmiş listesi.
9. Iterator: 1. adımdaki salon `sira`, `sahne` ve `bos_sahne` sırasıyla gezilir (ilk 10 koltuk;
   `sahne` sırasında A-1-8'den sonra `B-1-1` gelir); `koltuk_bul('B-2-6')`; 8. adımdaki gişede
   F1 A-1-2 satılır ve `yan_yana_bos_bul('F1', 3) -> A-1-6, A-1-7, A-1-8`.
10. Template Method: aynı gişenin raporu CSV ve Markdown biçiminde yazdırılır
    (`**Toplam:** 2 bilet, 400.00 TL`).

## 6. Kalıp gereksinimleri (ders kuralları)

- En az dört GoF kalıbı; yaratımsal, yapısal ve davranışsal gruplardan en az biri.
  Bu projede: Factory Method, Composite, Decorator, Strategy, State; 1. genişletme ödeviyle
  Adapter ve Command ([GENISLETME.md](GENISLETME.md)); 2. genişletme ödeviyle Iterator ve
  Template Method ([GENISLETME-2.md](GENISLETME-2.md)).
- Her rol ayrı ve anlamlı adlandırılmış bir sınıfla karşılanır; arayüzler `abc.ABC` ile yazılır.
- Kalıplar elle yazılır (çerçeve veya kütüphanenin hazır kalıbı sayılmaz).
- Her rol, kodda `# [Kalıp adı kalıbı] Rol: RolAdı` biçiminde yorumla işaretlenir.
- Ayrıntılar ve bütün imzalar: [TASARIM.md](TASARIM.md).

## 7. Gereksinim → test eşlemesi

| Kural | Test dosyası |
| --- | --- |
| K1 | `tests/test_durum.py`, `tests/test_gise.py` |
| K2 | `tests/test_salon.py`, `tests/test_arayuz.py` (harita) |
| K3 | `tests/test_etkinlik.py` |
| K4 | `tests/test_fiyat.py`, `tests/test_gise.py` |
| K5, K6 | `tests/test_ekstra.py`, `tests/test_gise.py` |
| K7, K8, K9, K10 | `tests/test_gise.py` |
| K11 | `tests/test_odeme.py`, `tests/test_gise.py` (`OdemeTestleri`) |
| K12 | `tests/test_komut.py`, `tests/test_arayuz.py` |
| K13 | `tests/test_gezinti.py`, `tests/test_gise.py` (`YanYanaBosKoltukTestleri`), `tests/test_arayuz.py` |
| K14 | `tests/test_rapor.py`, `tests/test_arayuz.py` (`YanYanaVeDisaAktarmaMenuTestleri`) |
| Bölüm 4 | `tests/test_gise.py` (`OrnekVeriTestleri`) |
| Bölüm 5 | `tests/test_arayuz.py` |
| Bölüm 6 | `tests/test_kalip_yapisi.py` |
