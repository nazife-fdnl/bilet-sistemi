# Tasarım Dokümanı ve Kalıp Haritası

Bu doküman sistemin **nasıl** kurulduğunu anlatır: katmanlar, dokuz tasarım kalıbı, her
kalıbın rolleri, dosyaları ve UML sınıf diyagramı, değerlendirilen alternatif, seçilen
çözümün bedeli, kapsam değişiklikleri kaydı ve bütün genel sınıfların imzaları (bölüm 9).
Davranış kuralları için [GEREKSINIMLER.md](GEREKSINIMLER.md).

## 1. Katmanlar

```
main.py                         giriş noktası (menü / --demo / --kaliplar)
└── bilet_sistemi/arayuz/       menülü arayüz (Command Client), koltuk haritası, demolar
    ├── bilet_sistemi/komut/    Command: komutlar ve işlem yöneticisi (Invoker)
    ├── bilet_sistemi/rapor/    Template Method: satış raporu iskeleti ve biçimleri
    └── bilet_sistemi/uygulama/ BiletGisesi (Adapter Client, Command Receiver), Etkinlik, Satis, örnek veri
        ├── salon/              Composite  (+ State'in Context'i: Koltuk); Iterator: gezinti.py
        ├── durum/              State
        ├── etkinlik/           Factory Method  (+ Strategy'nin Context'i: EtkinlikBileti)
        ├── fiyat/              Strategy
        ├── ekstra/             Decorator
        └── odeme/              Adapter: ödeme arayüzü, adaptörler, simüle sağlayıcı kütüphaneleri
```

Bağımlılıklar yalnızca yukarıdan aşağıya doğrudur. Kalıp paketleri arayüzü ve uygulama
katmanını bilmez. `hatalar.py` ortak hataları, `para.py` Decimal yuvarlamayı tutar.

## 2. Kalıp haritası (özet)

| Kalıp | Grup | Çözdüğü problem | Rol → Sınıf → Dosya (`bilet_sistemi/` altında) |
| --- | --- | --- | --- |
| Factory Method | Yaratımsal | Etkinlik türüne göre farklı bilet üretmek | Product → `Bilet` → `etkinlik/bilet.py`<br>ConcreteProduct → `KonserBileti`, `TiyatroBileti`, `KonferansBileti` → `etkinlik/bilet.py`<br>Creator → `EtkinlikOlusturucu` → `etkinlik/olusturucu.py`<br>ConcreteCreator → `KonserOlusturucu`, `TiyatroOlusturucu`, `KonferansOlusturucu` → `etkinlik/olusturucu.py` |
| Composite | Yapısal | Salon ağacını tek arayüzle sorgulamak | Component → `SalonBileseni` → `salon/koltuk.py`<br>Leaf → `Koltuk` → `salon/koltuk.py`<br>Composite → `KoltukGrubu` → `salon/koltuk_grubu.py` |
| Decorator | Yapısal | Bağımsız ekstraları bilete eklemek | Component → `Bilet` → `etkinlik/bilet.py`<br>ConcreteComponent → `KonserBileti`, `TiyatroBileti`, `KonferansBileti` → `etkinlik/bilet.py`<br>Decorator → `EkstraHizmet` → `ekstra/hizmet.py`<br>ConcreteDecorator → `VipGiris`, `IptalSigortasi`, `Otopark` → `ekstra/hizmet.py` |
| Strategy | Davranışsal | Değiştirilebilir fiyat kuralları | Strategy → `FiyatStratejisi` → `fiyat/strateji.py`<br>ConcreteStrategy → `StandartFiyat`, `OgrenciIndirimi`, `ErkenKayitIndirimi`, `KurumsalIndirim` → `fiyat/strateji.py`<br>Context → `EtkinlikBileti` → `etkinlik/bilet.py` |
| State | Davranışsal | Duruma bağlı koltuk işlemleri | State → `KoltukDurumu` → `durum/durumlar.py`<br>ConcreteState → `BosDurum`, `TutulduDurum`, `SatildiDurum` → `durum/durumlar.py`<br>Context → `Koltuk` → `salon/koltuk.py` |
| **Adapter** | Yapısal | Farklı arayüzlü ödeme sağlayıcısı kütüphanelerini tek ödeme arayüzüyle kullanmak | Target → `OdemeYontemi` → `odeme/yontemler.py`<br>Adapter → `KartPosAdaptoru`, `DijitalCuzdanAdaptoru` → `odeme/yontemler.py`<br>Adaptee → `KartPosClient`, `DijitalCuzdanApi` → `odeme/harici.py`<br>Client → `BiletGisesi` → `uygulama/gise.py` |
| **Command** | Davranışsal | Gişe işlemlerini geri almak, yinelemek ve geçmişte tutmak | Command → `Komut` → `komut/komutlar.py`<br>ConcreteCommand → `SatinAlKomutu`, `KoltukTutKomutu`, `KoltukBirakKomutu`, `SatisIptalKomutu` → `komut/komutlar.py`<br>Invoker → `IslemYoneticisi` → `komut/komutlar.py`<br>Receiver → `BiletGisesi` → `uygulama/gise.py`<br>Client → `KomutSatiriArayuzu` → `arayuz/cli.py` |
| **Iterator** | Davranışsal | Salon ağacındaki koltukları ağacın yapısını bilmeden farklı sıralarla gezmek | Iterator → `KoltukIteratoru` → `salon/gezinti.py`<br>ConcreteIterator → `SiraSiraIteratoru`, `SahneyeYakinIteratoru`, `BosKoltukIteratoru` → `salon/gezinti.py`<br>Aggregate → `KoltukKoleksiyonu` → `salon/gezinti.py`<br>ConcreteAggregate → `KoltukGrubu` → `salon/koltuk_grubu.py` |
| **Template Method** | Davranışsal | Satış raporunu aynı adım sırasıyla farklı biçimlerde üretmek | AbstractClass → `SatisRaporu` (şablon metot `olustur`) → `rapor/raporlar.py`<br>ConcreteClass → `MetinRaporu`, `CsvRaporu`, `MarkdownRaporu` → `rapor/raporlar.py` |

Adapter ve Command, eğitmenin 1. genişletme ödevinde (Singleton, Factory, Command, Adapter
listesinden iki kalıp) seçilen kalıplardır: [GENISLETME.md](GENISLETME.md). Iterator ve Template
Method, 2. genişletme ödevinde (Facade, Template, Iterator, Composite listesinden iki kalıp)
seçilen kalıplardır: [GENISLETME-2.md](GENISLETME-2.md).

Dile gömülü kısayol (lambda yerine strateji, desen eşleme yerine visitor vb.) **hiçbir
kalıpta kullanılmamıştır**; her rol bir sınıftır. Çerçeve kalıbı kullanılmamıştır.
`uygulama/gise.py` modülündeki `TARIFELER` sözlüğünün lambdaları yalnızca menü kodunu bir
strateji **nesnesine** çevirir; Strategy rolünü üstlenmez.
`EtkinlikBileti.fiyat()` içinde alt sınıfın `tur_fiyati()` adımını çağırmak tek adımlı bir
Template Method benzeridir; bu yüzden ilk beş kalıp arasında sayılmamıştı. Template Method
kalıbı olarak sayılan, 2. genişletmede yazılan `rapor/` paketidir (bölüm 3.9): birden çok
soyut adım, kanca (hook) adımlar ve alt sınıflarda yeniden yazılmayan bir şablon metot.

## 3. Kalıplar

### 3.1 State: koltuk durumları

**Problem.** Koltukta yapılabilecek işlemler (tut, sat, bırak, iptal) durumuna göre değişir.
Kalıpsız çözümde `Koltuk` içinde dört metodun her birinde üç dallı bir `if/elif` olur (12 dal);
yeni bir durum eklemek dört metodu birden değiştirir.

**Çözüm.** Her durum `KoltukDurumu` arayüzünü uygulayan bir sınıftır ve o durumda hangi
işlemin yapılabileceğini kendisi bilir. `Koltuk` işi o anki durum nesnesine devreder
(`self._durum.tut(self)`); izin verilen işlem `koltuk.durumu_degistir(YeniDurum())` ile geçiş
yapar, izin verilmeyen `GecersizIslemHatasi` fırlatır. Üç durum birbirini oluşturduğu için
döngüsel içe aktarmayı önlemek amacıyla arayüzle birlikte aynı dosyadadır (`durum/durumlar.py`).

```mermaid
stateDiagram-v2
    [*] --> Bos
    Bos --> Tutuldu: tut()
    Bos --> Satildi: sat()
    Tutuldu --> Satildi: sat()
    Tutuldu --> Bos: birak()
    Satildi --> Bos: iptal_et()
```

```mermaid
classDiagram
    class Koltuk {
        -_durum: KoltukDurumu
        +tut()
        +sat()
        +birak()
        +iptal_et()
        +musait_mi() bool
        +satilabilir_mi() bool
        +durumu_degistir(yeni_durum)
    }
    class KoltukDurumu {
        <<abstract>>
        +ad: str
        +musait_mi() bool
        +satilabilir_mi() bool
        +tut(koltuk)
        +sat(koltuk)
        +birak(koltuk)
        +iptal_et(koltuk)
    }
    Koltuk --> KoltukDurumu : Context → State
    KoltukDurumu <|-- BosDurum
    KoltukDurumu <|-- TutulduDurum
    KoltukDurumu <|-- SatildiDurum
```

**Alternatif.** Durumu bir `str` / `Enum` alanında tutup `Koltuk` metotlarında `if/elif`.
**Bedel.** Daha fazla sınıf (1 arayüz + 3 durum); geçişler birden fazla dosyaya dağılır ve
durum nesneleri `Koltuk`'un `durumu_degistir` metodunu bilmek zorundadır.

### 3.2 Composite: salon ağacı

**Problem.** "Kaç boş koltuk var?" sorusu bazen salona, bazen bloğa, bazen sıraya sorulur.
Kalıpsız çözümde her seviye için iç içe döngüler ve tip kontrolleri gerekir; yeni bir seviye
(loca) bütün döngüleri değiştirir.

**Çözüm.** `Koltuk` (Leaf) ve `KoltukGrubu` (Composite) aynı `SalonBileseni` arayüzünü
uygular. Grup hesap yapmaz; çocuklarına sorup toplar:
`sum(c.bos_koltuk_sayisi() for c in self._cocuklar)`. Salon, blok ve sıra davranışları aynı
olduğu için ayrı sınıflar değil, `tur` alanı farklı `KoltukGrubu` nesneleridir.

```mermaid
classDiagram
    class SalonBileseni {
        <<abstract>>
        +ad: str
        +kapasite() int
        +bos_koltuk_sayisi() int
        +koltuklar() List~Koltuk~
    }
    class Koltuk {
        +kod: str
        +sira_no: int
        +kategori: str
    }
    class KoltukGrubu {
        +tur: str
        +ekle(bilesen)
        +cikar(bilesen)
        +cocuklar() List
        +koltuk_bul(kod) Koltuk
    }
    SalonBileseni <|-- Koltuk : Leaf
    SalonBileseni <|-- KoltukGrubu : Composite
    KoltukGrubu o-- "*" SalonBileseni : çocuklar
```

**Alternatif.** `Salon`, `Blok`, `Sira` için ayrı sınıflar ve her birinde ayrı döngü.
**Bedel.** "Güvenli" Composite seçildi: `ekle` / `cikar` yalnızca `KoltukGrubu`'nda vardır,
bu yüzden yaprak ile grup arasındaki fark istemciye **açıktır**; gruba ekleme yapan veya
ağacı çizen kod (`arayuz/gorunum.py`) gerçek türü (`isinstance`) bilmek zorundadır.
Harita çizimi ve `salon_olustur` üç seviyeli (blok → sıra → koltuk) düzeni varsayar.
Her sorgu ağacın tamamını gezer (bu boyutta önemsiz). Ağacın bozulmasını önlemek için
`ekle` bir grubun kendi içine veya aynı bileşenin iki kez eklenmesini reddeder.

### 3.3 Factory Method: etkinlik türüne göre bilet

**Problem.** Konser, tiyatro ve konferans biletlerinin fiyat kuralı ve açıklaması farklı.
Kalıpsız çözümde bilet oluşturulan her yerde `if tur == "konser": ...` zinciri olur; yeni
etkinlik türü bütün zincirleri değiştirir.

**Çözüm.** `EtkinlikOlusturucu.bilet_sat()` ortak satış adımını yürütür (bileti üret,
koltuğu sat, bileti döndür) ama hangi bileti üreteceğini bilmez; bu kararı alt sınıfların
yazdığı soyut `bilet_olustur()` fabrika metoduna bırakır. `KonserOlusturucu` → `KonserBileti`,
vb. Satış kodu yalnızca `Bilet` arayüzünü görür.

```mermaid
classDiagram
    class EtkinlikOlusturucu {
        <<abstract>>
        +etkinlik_adi: str
        +taban_fiyat: Decimal
        +bilet_olustur(koltuk, fiyat_stratejisi)* Bilet
        +bilet_sat(koltuk, fiyat_stratejisi) Bilet
    }
    class Bilet {
        <<abstract>>
        +aciklama() str
        +fiyat() Decimal
    }
    EtkinlikOlusturucu <|-- KonserOlusturucu
    EtkinlikOlusturucu <|-- TiyatroOlusturucu
    EtkinlikOlusturucu <|-- KonferansOlusturucu
    Bilet <|-- KonserBileti
    Bilet <|-- TiyatroBileti
    Bilet <|-- KonferansBileti
    KonserOlusturucu ..> KonserBileti : üretir
    TiyatroOlusturucu ..> TiyatroBileti : üretir
    KonferansOlusturucu ..> KonferansBileti : üretir
```

(Somut biletler aradaki `EtkinlikBileti` sınıfından türer; diyagramı sade tutmak için gösterilmedi.)

**Alternatif.** Tek bir `BiletFabrikasi.olustur(tur)` içinde `if/elif` (Simple Factory) veya
istemcide doğrudan `KonserBileti(...)`.
**Bedel.** Her yeni bilet türü için iki sınıf (ürün + oluşturucu) yazılır; paralel sınıf
hiyerarşisi oluşur. Somut oluşturucular şu an yalnızca doğru ürünü kurar; türe özgü satış
adımları (ör. konserde yaş kontrolü) gerekirse oluşturucunun içine eklenir. Etkinlik adı ve
taban fiyat hem `Etkinlik`'te hem oluşturucuda tutulur (örnek veride ikisi aynı verilir).

### 3.4 Strategy: fiyat kuralları

**Problem.** Öğrenci, erken kayıt ve kurumsal indirimleri ayrı algoritmalardır ve satış
anında seçilir. Kalıpsız çözümde `fiyat()` içinde `if musteri == ...` zinciri olur; yeni
indirim bilet sınıfını değiştirir.

**Çözüm.** Her kural `FiyatStratejisi.uygula(tutar)` yöntemini uygulayan bir sınıftır.
`EtkinlikBileti` (Context) stratejiyi bir alanda tutar ve
`fiyat() = yuvarla(strateji.uygula(tur_fiyati()))` hesaplar. Strateji verilmezse
`StandartFiyat` kullanılır; strateji çalışma anında değiştirilebilir. Somut biletler yalnızca
`tur_fiyati()` yazar; indirim tek yerde uygulanır.

```mermaid
classDiagram
    class EtkinlikBileti {
        <<abstract>>
        +fiyat_stratejisi: FiyatStratejisi
        +tur_fiyati()* Decimal
        +fiyat() Decimal
    }
    class FiyatStratejisi {
        <<abstract>>
        +ad: str
        +uygula(tutar) Decimal
    }
    class ErkenKayitIndirimi {
        +etkinlige_kalan_gun: int
    }
    EtkinlikBileti --> FiyatStratejisi : Context → Strategy
    FiyatStratejisi <|-- StandartFiyat
    FiyatStratejisi <|-- OgrenciIndirimi
    FiyatStratejisi <|-- ErkenKayitIndirimi
    FiyatStratejisi <|-- KurumsalIndirim
```

**Alternatif.** Tarife kodunu bilette tutup `fiyat()` içinde `if/elif`; veya her tarife için
bilet alt sınıfı (`OgrenciKonserBileti` ...).
**Bedel.** İstemci (gişe) hangi stratejiyi seçeceğini bilmek zorundadır; `ErkenKayitIndirimi`
gibi bağlama ihtiyaç duyan stratejiler veriyi (kalan gün) yapıcıdan alır.

### 3.5 Decorator: ekstra hizmetler

**Problem.** VIP giriş, otopark ve iptal sigortası birbirinden bağımsızdır, istenen sayıda ve
sırada eklenebilir. Kalıtımla her kombinasyon için sınıf gerekir
(`KonserBiletiVipOtopark`...): "sınıf patlaması".

**Çözüm.** `EkstraHizmet` hem `Bilet`'tir hem içinde bir `Bilet` tutar. `aciklama()` ve
`fiyat()` isteklerini içteki bilete iletir, kendi katkısını ekler. İçteki fiyat bir kez
hesaplanıp hizmete verilir: `ic = self._bilet.fiyat(); return yuvarla(ic + self.hizmet_ucreti(ic))`
(her katman içtekini bir kez sorar; iç içe sigortada hesap üstel büyümez). Kullanım:
`IptalSigortasi(Otopark(VipGiris(bilet)))`.

```mermaid
classDiagram
    class Bilet {
        <<abstract>>
        +aciklama() str
        +fiyat() Decimal
    }
    class EkstraHizmet {
        <<abstract>>
        -_bilet: Bilet
        +hizmet_adi: str
        +hizmet_ucreti(ic_fiyat)* Decimal
        +aciklama() str
        +fiyat() Decimal
    }
    Bilet <|-- KonserBileti : ConcreteComponent
    Bilet <|-- TiyatroBileti : ConcreteComponent
    Bilet <|-- KonferansBileti : ConcreteComponent
    Bilet <|-- EkstraHizmet : Decorator
    EkstraHizmet o-- Bilet : sarar
    EkstraHizmet <|-- VipGiris
    EkstraHizmet <|-- IptalSigortasi
    EkstraHizmet <|-- Otopark
```

**Alternatif.** Bilette `ekstralar: list` alanı ve fiyat hesabında döngü; veya her
kombinasyon için alt sınıf.
**Bedel.** Sarma sırası sonucu değiştirir (sigorta en dışta önceki ekstraları da sigortalar:
715 TL, içte 700 TL). Sarılmış nesne yalnızca `Bilet` arayüzünü sunar; `koltuk` gibi somut
bilet alanlarına ulaşılamaz. Bu yüzden `Satis` kaydı koltuğu ayrıca tutar.

### 3.6 Adapter: ödeme sağlayıcıları

**Problem.** Satışta ödeme alınır ve iptalde iade edilir. Kart ve cüzdan sağlayıcıları kendi
hazır kütüphanelerini verir; bu kütüphaneler değiştirilemez ve arayüzleri birbirinden ve
bizim beklediğimizden farklıdır: `KartPosClient.charge(amount_minor, currency, reference)`
tutarı **kuruş** (int) alır ve sonucu **sözlükle** döndürür; `DijitalCuzdanApi` **iki adımlı**
(`islem_baslat` + `islem_onayla`) çalışır, tutarı **metin** alır ve kendi `CuzdanHatasi`'nı
fırlatır. Kalıpsız çözümde gişe her sağlayıcıyı ayrı ayrı tanır; kuruş dönüşümü, adım sırası
ve hata çevirisi satış koduna dağılır, yeni sağlayıcı satış kodunu değiştirir.

**Çözüm.** Gişe (Client) yalnızca `OdemeYontemi` (Target) arayüzünü bilir:
`odeme_al(tutar: Decimal, aciklama) -> OdemeKaydi` ve `iade_et(kayit)`. Her sağlayıcı için bir
adaptör bu arayüzü uygular ve sağlayıcı kütüphanesini (Adaptee) içinde tutar (nesne
adaptörü). `KartPosAdaptoru` TL'yi kuruşa çevirir, `"TRY"` gönderir, `status` alanını
yorumlar; `DijitalCuzdanAdaptoru` iki adımı tek çağrıda yapar ve `CuzdanHatasi`'nı
`OdemeReddedildiHatasi`'na çevirir. `NakitOdeme` dış kütüphane kullanmadığı için arayüzü
doğrudan uygular (Adapter değildir). `odeme/harici.py`'deki sınıflar gerçek sağlayıcı
SDK'larını **simüle eder**; gerçek bir bankaya bağlanılmaz.

```mermaid
classDiagram
    class BiletGisesi {
        +satin_al(…, odeme)
        +satis_iptal(no)
    }
    class OdemeYontemi {
        <<abstract>>
        +ad: str
        +odeme_al(tutar, aciklama)* OdemeKaydi
        +iade_et(kayit)*
    }
    class KartPosAdaptoru {
        -_istemci: KartPosClient
    }
    class DijitalCuzdanAdaptoru {
        -_api: DijitalCuzdanApi
    }
    class KartPosClient {
        +charge(amount_minor, currency, reference) dict
        +refund(transaction_id) dict
    }
    class DijitalCuzdanApi {
        +islem_baslat(tutar_metin, aciklama) str
        +islem_onayla(jeton)
        +islem_geri_al(jeton)
    }
    BiletGisesi --> OdemeYontemi : Client → Target
    OdemeYontemi <|-- KartPosAdaptoru : Adapter
    OdemeYontemi <|-- DijitalCuzdanAdaptoru : Adapter
    OdemeYontemi <|-- NakitOdeme
    KartPosAdaptoru --> KartPosClient : Adaptee
    DijitalCuzdanAdaptoru --> DijitalCuzdanApi : Adaptee
```

**Alternatif.** Gişede `if odeme == "kart": istemci.charge(...) elif ...` ile her sağlayıcıyı
doğrudan çağırmak; ya da sağlayıcı sınıflarından türeyip arayüzü eklemek (sınıf adaptörü).
**Bedel.** Her sağlayıcı için bir adaptör sınıfı yazılır. Adaptör, sağlayıcının
yeteneklerinden yalnızca hedef arayüzde karşılığı olanları sunar (ör. kısmi iade
kullanılamaz). Nesne adaptörü seçildi; kalıtım yerine içerme, sağlayıcı sınıfına bağımlılığı
azaltır ve testte sahte istemci verilmesine izin verir.

### 3.7 Command: geri al, yinele, işlem geçmişi

**Problem.** Gişe görevlisi yanlış işlem yapabilir (yanlış koltuğu satmak, tutmak, bir satışı
yanlışlıkla iptal etmek). Son işlemi geri almak, geri aldığını yinelemek ve yapılanları
listelemek gerekir. Kalıpsız çözümde menü her işlemin tersini kendisi bilmek zorunda kalır
(`if son_islem == "satis": ... elif ...`), işlemin parametreleri ayrı ayrı saklanır, yeni bir
işlem türü menüdeki bütün geri alma kodunu değiştirir.

**Çözüm.** Her gişe işlemi `Komut` (Command) arayüzünü uygulayan bir sınıftır:
`calistir()`, `geri_al()` ve geçmişte gösterilen `aciklama`. Komut, alıcısını (Receiver:
`BiletGisesi`) ve işlemin parametrelerini kendi içinde tutar; geri alma için gereken bilgiyi
de çalışırken saklar (ör. satılan koltuğun önceden tutulmuş olduğu). `IslemYoneticisi`
(Invoker) komutları çalıştırır ve iki yığında tutar: yapılanlar (geri alınabilir) ve geri
alınanlar (yinelenebilir). Hangi komutun ne yaptığını bilmez. Menü (Client) seçilen işlemin
komutunu kurup yöneticiye verir.

| Komut | `calistir()` | `geri_al()` |
| --- | --- | --- |
| `SatinAlKomutu` | ilk kez: `gise.satin_al(...)` (ödeme alınır); yinelemede: `gise.satis_geri_yukle(no)` (aynı satış) | `gise.satis_iptal(no)` (ödeme iade edilir); koltuk önceden tutulmuşsa yeniden tutulur |
| `KoltukTutKomutu` | `gise.koltuk_tut(...)` | `gise.koltuk_birak(...)` |
| `KoltukBirakKomutu` | `gise.koltuk_birak(...)` | `gise.koltuk_tut(...)` |
| `SatisIptalKomutu` | `gise.satis_iptal(no)` | `gise.satis_geri_yukle(no)`: aynı satış aynı numarayla geri gelir, ödeme yeniden alınır |

```mermaid
classDiagram
    class Komut {
        <<abstract>>
        +aciklama: str
        +calistir()*
        +geri_al()*
    }
    class IslemYoneticisi {
        -_yapilanlar: List~Komut~
        -_geri_alinanlar: List~Komut~
        +calistir(komut) Komut
        +geri_al() Komut
        +yinele() Komut
        +gecmis() List
    }
    class BiletGisesi {
        +satin_al()
        +satis_iptal(no)
        +satis_geri_yukle(no)
        +koltuk_tut()
        +koltuk_birak()
    }
    class KomutSatiriArayuzu
    Komut <|-- SatinAlKomutu
    Komut <|-- KoltukTutKomutu
    Komut <|-- KoltukBirakKomutu
    Komut <|-- SatisIptalKomutu
    IslemYoneticisi o-- Komut : Invoker
    SatinAlKomutu --> BiletGisesi : Receiver
    KoltukTutKomutu --> BiletGisesi
    KoltukBirakKomutu --> BiletGisesi
    SatisIptalKomutu --> BiletGisesi
    KomutSatiriArayuzu ..> Komut : oluşturur (Client)
    KomutSatiriArayuzu --> IslemYoneticisi
```

Kurallar: başarısız olan komut geçmişe yazılmaz; geri alma başarısız olursa (ör. iptali geri
almak için ödeme reddedildi) komut geçmişte kalır; yeni bir komut çalışınca yinelenebilirler
silinir; satın almanın yinelenmesi aynı satışı aynı numarayla geri getirir (ödeme yeniden
alınır), böylece o satışa bağlı sonraki komutlar (ör. iptali) de yinelenebilir.

**Alternatif.** Menüde son işlemin türünü ve parametrelerini saklayıp `if/elif` ile tersini
çalıştırmak; ya da geri almak için gişenin bütün durumunu kopyalamak (Memento).
**Bedel.** Her işlem türü için bir komut sınıfı yazılır; her komut tersini doğru bilmek
zorundadır (koltuğun eski durumu gibi bilgileri saklamalıdır). Menü dışından (doğrudan
`BiletGisesi` üzerinden) yapılan işlemler geçmişe girmez; geçmiş tek kullanıcılı gişe içindir.

### 3.8 Iterator: salon koltuklarını farklı sıralarla gezmek

**Problem.** Koltuklar salon → blok → sıra → koltuk ağacında (Composite) durur. Satış
görevlisi koltukları farklı sıralarla görmek ister: blok blok, sahneye en yakın sıralardan
başlayarak ya da yalnızca boş olanlar. "3 kişilik aile için yan yana boş koltuk" araması da
koltukları belirli bir sırayla gezmeyi gerektirir. Kalıpsız çözümde her özellik ağacı kendi
içinde özyinelemeli olarak dolaşır (`for blok in salon.cocuklar(): for sira in ...`), ağacın
yapısı bütün bu kodlara dağılır ve her yeni gezme sırası yeni bir dolaşma fonksiyonu demektir.

**Çözüm.** Gezme işi iterator nesnelerine verilir. `KoltukIteratoru` (Iterator) koltukları
tek tek veren arayüzdür; Python'un `__iter__`/`__next__` protokolünü uygular, böylece `for`
döngüsüyle kullanılır, `basa_don()` ile yeniden sarılır. Somut iteratörler:

| Iterator | Gezme sırası | Nasıl |
| --- | --- | --- |
| `SiraSiraIteratoru` | Ağaçtaki ekleniş sırası (A-1-1, A-1-2, …, A-2-1, …, B-1-1) | Ağacı derinlik öncelikli, **adım adım** gezer: nerede kaldığını bir yığında tutar, koltukları önceden listeye toplamaz |
| `SahneyeYakinIteratoru` | Önce bütün blokların 1. sıraları, sonra 2. sıraları… | Koltukları `sira_no`'ya göre kararlı sıralar (aynı sırada blok ve koltuk sırası korunur) |
| `BosKoltukIteratoru` | Sardığı iterator'ın sırası, yalnızca satışa açık koltuklar | Başka bir `KoltukIteratoru`'nu sarar ve dolu/tutulan koltukları atlar |

`KoltukKoleksiyonu` (Aggregate) kendi iterator'ını üreten arayüzdür; `KoltukGrubu`
(ConcreteAggregate) `olustur_iterator(sira)` ile `"sira"`, `"sahne"`, `"bos"`, `"bos_sahne"`
anahtarlarına karşılık gelen iterator'ı kurar. `for koltuk in salon` varsayılan (sıra sıra)
iterator'ı kullanır. İteratörleri kullanan özellikler:

- `KoltukGrubu.koltuk_bul`: iterator ile arar, aranan koltuk bulununca durur.
- `BiletGisesi.yan_yana_bos_bul(etkinlik_kodu, adet)`: `"bos_sahne"` iterator'ıyla gezer;
  aynı sırada numarası ardışık koltukları bir grup sayar, grup `adet`'e ulaşınca döner.
  Gişe salonun iç yapısını hiç görmez. Menü 11 bulunan koltukları onaylanırsa
  `KoltukTutKomutu` ile tutar (Command ile birlikte çalışır).
- Menü 13 "Koltukları sırayla listele": kullanıcı `GEZINME_SIRALARI`'ndan bir sıra seçer,
  koltuklar `olustur_iterator(sira)` ile listelenir.

```mermaid
classDiagram
    class KoltukIteratoru {
        <<abstract>>
        +__iter__() KoltukIteratoru
        +__next__()* Koltuk
        +basa_don()*
    }
    class SiraSiraIteratoru {
        -_kok: SalonBileseni
        -_yigin: List
    }
    class SahneyeYakinIteratoru {
        -_liste: List~Koltuk~
        -_konum: int
    }
    class BosKoltukIteratoru {
        -_kaynak: KoltukIteratoru
    }
    class KoltukKoleksiyonu {
        <<abstract>>
        +olustur_iterator(sira)* KoltukIteratoru
        +__iter__() KoltukIteratoru
    }
    class KoltukGrubu {
        +olustur_iterator(sira) KoltukIteratoru
        +koltuk_bul(kod)
    }
    class BiletGisesi {
        +yan_yana_bos_bul(etkinlik_kodu, adet) List~Koltuk~
    }
    KoltukIteratoru <|-- SiraSiraIteratoru
    KoltukIteratoru <|-- SahneyeYakinIteratoru
    KoltukIteratoru <|-- BosKoltukIteratoru
    BosKoltukIteratoru o-- KoltukIteratoru : sarar
    KoltukKoleksiyonu <|-- KoltukGrubu
    SalonBileseni <|-- KoltukGrubu
    KoltukGrubu ..> KoltukIteratoru : oluşturur
    SiraSiraIteratoru --> SalonBileseni : gezer
    BiletGisesi ..> KoltukIteratoru : kullanır
```

**Composite ile ilişkisi.** Composite ağacı **kurar** ve her seviyeye aynı soruyu (kapasite,
boş koltuk) sordurur; Iterator bu ağacın **elemanlarını sırayla verir**. İkisi GoF'ta da
birlikte anlatılır. `KoltukGrubu` iki kalıpta birden rol alır: Composite ve ConcreteAggregate.

**Alternatif.** `koltuklar()` listesini alıp her yerde `sorted()`/`filter` ile sıralamak; ya
da Python üreteç fonksiyonları (`yield`). Üreteçler aynı işi kısa yapar, fakat kalıbın
rollerini (Iterator arayüzü, ConcreteIterator, Aggregate) görünür kılmaz ve `basa_don` gibi
bir arayüz sözleşmesi sunmaz. Sınıf olarak yazılan iteratörler ayrıca birbirini sarabilir
(`BosKoltukIteratoru(SahneyeYakinIteratoru(...))`) ve gişeye tek bir tür (`KoltukIteratoru`)
olarak verilir; bu yüzden sınıflar tercih edildi.
**Bedel.** Üç iterator sınıfı ve bir Aggregate arayüzü eklendi. `SahneyeYakinIteratoru`
sıralama yapabilmek için koltukları başta bir kez listeler (tembel değildir). Gezinme
sırasında ağaca blok eklemek, o anda gezilen grubun çocuk listesi kopya olduğundan yeni bloğu
göstermez; yeni bir iterator alınmalıdır.

### 3.9 Template Method: satış raporunu farklı biçimlerde dışa aktarmak

**Problem.** Satış raporu ekranda okunmalı, Excel'de açılmalı ve paylaşılabilmeli: düz metin,
CSV ve Markdown. Üç biçimde de adımlar aynıdır: başlık, her satış için bir satır, (isteğe
bağlı) etkinlik özeti, toplam; toplam her biçimde aynı kurala göre (yalnızca geçerli satışlar)
hesaplanmalıdır. Kalıpsız çözümde her biçim için ayrı bir fonksiyon yazılır, adım sırası ve
toplam hesabı üç yerde tekrarlanır; bir kural değişince (ör. iptaller toplamdan çıkarılsın)
üç fonksiyon birden değişir.

**Çözüm.** `SatisRaporu` (AbstractClass) adımların sırasını **bir kez**, şablon metot
`olustur(gise)` içinde yazar. Bu metot alt sınıflarda yeniden yazılmaz (`@final` ile
işaretli; testle de denetlenir). Adımlar üç türdür:

| Adım | Tür | Varsayılan | Kim değiştirir |
| --- | --- | --- | --- |
| `baslik()`, `satis_satiri(satis)`, `toplam_satirlari(adet, ciro)`, `uzanti` | Soyut (zorunlu) | yok | Her biçim |
| `satis_dahil_mi(satis)` | Kanca (hook) | `True` (iptaller dahil) | `MarkdownRaporu`: iptalleri gizler |
| `ozet_satirlari(gise)` | Kanca | boş | `MetinRaporu`: etkinlik bazında özet |
| `bos_rapor_satiri()` | Kanca | `None` | `MetinRaporu`: `Henüz satış yok.` |
| `dosya_kodlamasi()` | Kanca | `utf-8` | `CsvRaporu`: `utf-8-sig` (Excel Türkçe karakterleri doğru göstersin) |

Toplam ciro şablon metotta hesaplanır; biçimler yalnızca nasıl yazılacağını belirler.
`dosyaya_yaz(gise, yol)` da şablonun parçasıdır (`olustur` + kodlama kancası). Menü 7'deki
ekran raporu ve menü 12'deki dosyaya aktarma aynı `MetinRaporu` şablonundan çıkar.

```mermaid
classDiagram
    class SatisRaporu {
        <<abstract>>
        +uzanti* str
        +olustur(gise) str
        +dosyaya_yaz(gise, yol) Path
        +baslik()* List~str~
        +satis_satiri(satis)* str
        +toplam_satirlari(adet, ciro)* List~str~
        +satis_dahil_mi(satis) bool
        +ozet_satirlari(gise) List~str~
        +bos_rapor_satiri() str
        +dosya_kodlamasi() str
    }
    class MetinRaporu {
        +ozet_satirlari(gise)
        +bos_rapor_satiri()
    }
    class CsvRaporu {
        +dosya_kodlamasi()
    }
    class MarkdownRaporu {
        +satis_dahil_mi(satis)
    }
    SatisRaporu <|-- MetinRaporu
    SatisRaporu <|-- CsvRaporu
    SatisRaporu <|-- MarkdownRaporu
    SatisRaporu ..> BiletGisesi : satislar(), etkinlik_ozeti()
    KomutSatiriArayuzu ..> SatisRaporu : menü 7 ve 12
```

Diyagramda `olustur` ve `dosyaya_yaz` şablon metotlardır (alt sınıflar yeniden yazmaz);
`satis_dahil_mi`, `ozet_satirlari`, `bos_rapor_satiri`, `dosya_kodlamasi` kancalardır.

```mermaid
sequenceDiagram
    participant A as KomutSatiriArayuzu
    participant R as CsvRaporu (ConcreteClass)
    participant S as SatisRaporu.olustur (şablon metot)
    A->>R: dosyaya_yaz(gise, "satis_raporu.csv")
    R->>S: olustur(gise)
    S->>R: baslik()
    loop her satış
        S->>R: satis_dahil_mi(s) → True
        S->>R: satis_satiri(s)
    end
    S->>R: ozet_satirlari(gise) → [] (kanca, varsayılan)
    S->>S: ciro = geçerli satışların toplamı
    S->>R: toplam_satirlari(adet, ciro)
    R->>R: dosya_kodlamasi() → "utf-8-sig"
```

**Alternatif.** Biçimi Strategy olarak vermek: bir `RaporBicimi` nesnesi rapor sınıfına
verilir, rapor da adımları ona sorar. Strategy bütün algoritmayı değiştirilebilir kılar ve
çalışma anında takas sağlar; burada değişen algoritma değil, sabit bir iskeletin adımlarıdır.
Kalıtım + şablon metot, adım sırasının ve toplam hesabının tek yerde kalmasını garanti eder.
**Bedel.** Biçimler kalıtımla bağlıdır: yeni bir adım eklemek (ör. alt bilgi) temel sınıfı
değiştirir. Python'da `@final` yalnızca tip denetleyicisine bilgi verir; şablonun alt sınıfta
ezilmemesi kural ve testle korunur. Ekran raporu ile metin dosyası birebir aynı olduğu için
ekran için ayrı bir düzen istenirse yeni bir ConcreteClass yazılmalıdır.

## 4. Kalıpların birlikte çalışması: bilet satın alma

```mermaid
sequenceDiagram
    participant A as KomutSatiriArayuzu (Command Client)
    participant Y as IslemYoneticisi (Invoker)
    participant C as SatinAlKomutu (ConcreteCommand)
    participant G as BiletGisesi (Receiver, Adapter Client)
    participant P as KartPosAdaptoru (Adapter)
    participant O as KonserOlusturucu (Factory Method)
    participant K as Koltuk (State Context)
    A->>Y: calistir(SatinAlKomutu("K1","B-1-3","erken",["vip","sigorta"],"kart"))
    Y->>C: calistir()
    C->>G: satin_al(...)
    G->>G: koltuk_bul (Composite), ErkenKayitIndirimi(45) (Strategy), fiyat teklifi (Decorator) → 1045.00
    G->>P: odeme_al(1045.00)
    P->>P: KartPosClient.charge(104500, "TRY") → {"status": "APPROVED"}
    P-->>G: OdemeKaydi(KP-000001)
    G->>O: bilet_sat(koltuk, strateji)
    O->>K: sat() → BosDurum.sat → SatildiDurum
    O-->>G: KonserBileti → VipGiris(...) → IptalSigortasi(...)
    G-->>C: Satis(no=1, tutar=1045.00)
    Y->>Y: yapılanlar yığınına ekle
    A->>Y: geri_al()
    Y->>C: geri_al() → gise.satis_iptal(1) → P.iade_et, Koltuk.iptal_et
```

Satın almada ödeme koltuk satılmadan **önce** alınır: ödeme reddedilirse koltuk satılmaz;
ödeme alındıktan sonra koltuk satılamazsa (ör. bu arada satıldı) ödeme aynı yöntemle iade
edilir.

## 5. Bütün sistemin sınıf diyagramı

```mermaid
classDiagram
    direction LR
    class SalonBileseni {
        <<abstract>>
        +kapasite()
        +bos_koltuk_sayisi()
        +koltuklar()
    }
    class KoltukGrubu {
        +ekle()
        +koltuk_bul()
    }
    class Koltuk {
        +tut()
        +sat()
        +durumu_degistir()
    }
    SalonBileseni <|-- KoltukGrubu
    SalonBileseni <|-- Koltuk
    KoltukGrubu o-- SalonBileseni
    class KoltukDurumu {
        <<abstract>>
        +tut(k)
        +sat(k)
    }
    KoltukDurumu <|-- BosDurum
    KoltukDurumu <|-- TutulduDurum
    KoltukDurumu <|-- SatildiDurum
    Koltuk --> KoltukDurumu
    class Bilet {
        <<abstract>>
        +aciklama()
        +fiyat()
    }
    class EtkinlikBileti {
        <<abstract>>
        +tur_fiyati()
    }
    Bilet <|-- EtkinlikBileti
    EtkinlikBileti <|-- KonserBileti
    EtkinlikBileti <|-- TiyatroBileti
    EtkinlikBileti <|-- KonferansBileti
    EtkinlikBileti --> Koltuk
    class EtkinlikOlusturucu {
        <<abstract>>
        +bilet_olustur()
        +bilet_sat()
    }
    EtkinlikOlusturucu <|-- KonserOlusturucu
    EtkinlikOlusturucu <|-- TiyatroOlusturucu
    EtkinlikOlusturucu <|-- KonferansOlusturucu
    EtkinlikOlusturucu ..> Bilet
    class FiyatStratejisi {
        <<abstract>>
        +uygula(tutar)
    }
    FiyatStratejisi <|-- StandartFiyat
    FiyatStratejisi <|-- OgrenciIndirimi
    FiyatStratejisi <|-- ErkenKayitIndirimi
    FiyatStratejisi <|-- KurumsalIndirim
    EtkinlikBileti --> FiyatStratejisi
    class EkstraHizmet {
        <<abstract>>
        +hizmet_ucreti(ic_fiyat)
    }
    Bilet <|-- EkstraHizmet
    EkstraHizmet o-- Bilet
    EkstraHizmet <|-- VipGiris
    EkstraHizmet <|-- IptalSigortasi
    EkstraHizmet <|-- Otopark
    class OdemeYontemi {
        <<abstract>>
        +odeme_al()
        +iade_et()
    }
    OdemeYontemi <|-- KartPosAdaptoru
    OdemeYontemi <|-- DijitalCuzdanAdaptoru
    OdemeYontemi <|-- NakitOdeme
    KartPosAdaptoru --> KartPosClient
    DijitalCuzdanAdaptoru --> DijitalCuzdanApi
    class Komut {
        <<abstract>>
        +calistir()
        +geri_al()
    }
    Komut <|-- SatinAlKomutu
    Komut <|-- KoltukTutKomutu
    Komut <|-- KoltukBirakKomutu
    Komut <|-- SatisIptalKomutu
    IslemYoneticisi o-- Komut
    SatinAlKomutu --> BiletGisesi
    BiletGisesi --> OdemeYontemi
    class KoltukIteratoru {
        <<abstract>>
        +__next__()
        +basa_don()
    }
    KoltukIteratoru <|-- SiraSiraIteratoru
    KoltukIteratoru <|-- SahneyeYakinIteratoru
    KoltukIteratoru <|-- BosKoltukIteratoru
    class KoltukKoleksiyonu {
        <<abstract>>
        +olustur_iterator()
    }
    KoltukKoleksiyonu <|-- KoltukGrubu
    KoltukGrubu ..> KoltukIteratoru
    BiletGisesi ..> KoltukIteratoru : yan_yana_bos_bul
    class SatisRaporu {
        <<abstract>>
        +olustur()
    }
    SatisRaporu <|-- MetinRaporu
    SatisRaporu <|-- CsvRaporu
    SatisRaporu <|-- MarkdownRaporu
    SatisRaporu ..> BiletGisesi
```

## 6. Değişikliğe uyum

| Olası değişiklik | Kalıp | Eklenen | Değişen |
| --- | --- | --- | --- |
| Yeni etkinlik türü (spor müsabakası) | Factory Method | `SporBileti`, `SporOlusturucu` | yok (örnek veriye etkinlik eklenir) |
| Yeni indirim (grup indirimi) | Strategy | `GrupIndirimi` | `TARIFELER`'e bir satır |
| Yeni ekstra (yiyecek paketi) | Decorator | `YiyecekPaketi` | `EKSTRALAR`'a bir satır |
| Tutulan koltuk süre sonunda serbest kalsın | State | (gerekirse) süreli durum sınıfı | `TutulduDurum` |
| Yeni salon düzeni (loca) | Composite | yok | salon kurulumu; dört seviyeli bir düzen için `salon_olustur` ve `arayuz/gorunum.py` |
| Ayakta alan (numarasız kapasite) | Composite | yeni bir Leaf sınıfı (`AyaktaAlan`) | `arayuz/gorunum.py` (harita çizimi) |
| Yeni ödeme sağlayıcısı (ör. havale servisi) | Adapter | sağlayıcının adaptörü (ör. `HavaleAdaptoru`) | örnek veride ödeme yöntemleri sözlüğüne bir satır |
| Yeni geri alınabilir işlem (ör. tarife değiştirme) | Command | yeni komut sınıfı | menüde komutu oluşturan satır |
| Yeni gezme sırası (ör. yalnızca VIP koltuklar, koridor kenarından) | Iterator | yeni iterator sınıfı (ör. `KategoriIteratoru`) | `KoltukGrubu.olustur_iterator`'a bir anahtar, `GEZINME_SIRALARI`'na bir satır |
| Yeni rapor biçimi (ör. JSON, HTML) | Template Method | yeni ConcreteClass (ör. `HtmlRaporu`) | `RAPOR_BICIMLERI`'ne bir satır |

## 7. Kapsam değişiklikleri kaydı

Ders kuralına göre öğretim üyesi dönem içinde kapsam veya kural değişikliği açıklar; her
değişiklik karşılanır, Git'te etiketlenir ve buraya işlenir.

| # | Duyuru | Değişiklik | Git etiketi | Eklenen | Değişen | Kolaylaştıran |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 14.12.2026, eğitmen notu | Projeyi Singleton, Factory, Command, Adapter listesinden iki kalıpla genişletmek. Seçilen: **Adapter** (ödeme entegrasyonu) ve **Command** (geri al, yinele, işlem geçmişi). | `genisletme-1` | `odeme/` paketi: `OdemeYontemi`, `OdemeKaydi`, `NakitOdeme`, `KartPosAdaptoru`, `DijitalCuzdanAdaptoru`, `KartPosClient`, `DijitalCuzdanApi`, `CuzdanHatasi`; `komut/` paketi: `Komut`, dört komut sınıfı, `IslemYoneticisi`; `OdemeReddedildiHatasi`; `tests/test_odeme.py`, `tests/test_komut.py` | `BiletGisesi` (ödeme yöntemleri, ödeme/iade adımı, `satis_geri_yukle`), `Satis` (`odeme`, `odeme_kodu`), `ornek_gise`, `KomutSatiriArayuzu` (ödeme seçimi, 8-10 menü seçenekleri, işlemleri komutla yürütme), demolar | Mevcut beş kalıbın sınıflarına (State, Composite, Factory Method, Strategy, Decorator) **dokunulmadı**. Satın alma `BiletGisesi.satin_al` arkasında toplandığı için ödeme ve komut katmanı tek noktaya eklendi; State'in hazır geçişleri (`tut`/`birak`/`iptal_et`/`sat`) komutların ters işlemleri olarak doğrudan kullanıldı. |

| 2 | 20.12.2026, eğitmen notu | Projeyi Facade, Template, Iterator, Composite listesinden iki kalıpla genişletmek. Seçilen: **Iterator** (salonu farklı sıralarla gezme, yan yana boş koltuk arama) ve **Template Method** (satış raporunu metin, CSV, Markdown olarak dışa aktarma). Composite projede zaten vardı; Facade, `BiletGisesi` zaten bu görevi gördüğü için seçilmedi. | `genisletme-2` | `salon/gezinti.py`: `KoltukIteratoru`, `SiraSiraIteratoru`, `SahneyeYakinIteratoru`, `BosKoltukIteratoru`, `KoltukKoleksiyonu`, `GEZINME_SIRALARI`; `rapor/` paketi: `SatisRaporu`, `MetinRaporu`, `CsvRaporu`, `MarkdownRaporu`, `RAPOR_BICIMLERI`; `tests/test_gezinti.py`, `tests/test_rapor.py` | `KoltukGrubu` (ConcreteAggregate: `olustur_iterator`, `koltuk_bul` iterator ile), `BiletGisesi` (`yan_yana_bos_bul`), `KomutSatiriArayuzu` (menü 11-13, ekran raporu şablondan, `rapor_klasoru`), demolar | Composite ağacı hazır olduğu için iteratörler yalnızca gezme işini üstlendi; ağaç sınıflarına yalnızca `olustur_iterator` eklendi. Raporun verisi zaten `BiletGisesi.satislar()` ve `etkinlik_ozeti()` ile tek yerden alınabildiği için şablon metot uygulamaya dokunmadan yazıldı. Bulunan koltuklar mevcut `KoltukTutKomutu` ile tutulur (Command ile birlikte). |

Ayrıntılı gerekçe ve karıştırılabilecek kalıplardan ayrım: [GENISLETME.md](GENISLETME.md) (1),
[GENISLETME-2.md](GENISLETME-2.md) (2).

Değerlendirme sonrası yapılan iyileştirmeler (değişiklik kaydı değildir): satış tutarının
satış anında sabitlenmesi, Decorator'da iç fiyatın bir kez hesaplanması, `satilabilir_mi`
durumu, geçmiş etkinliğe satış engeli, Composite ağaç koruması; ajan yönerge dosyalarının
kaldırılması; küçük dosyaların birleştirilmesi (State arayüzü `durum/durumlar.py`'ye,
`SalonBileseni` `salon/koltuk.py`'ye, `salon_olustur` `salon/koltuk_grubu.py`'ye taşındı).

## 8. Kalıp dışı sınıflar

| Sınıf / dosya | Görevi |
| --- | --- |
| `EtkinlikBileti` | Somut biletlerin ortak verisi; aynı zamanda Strategy'nin Context'i. |
| `salon/koltuk_grubu.py` → `salon_olustur` | Salon ağacını tek çağrıyla kuran yardımcı fonksiyon. |
| `para.py` → `yuvarla` | Decimal tutarı iki basamağa yuvarlar. |
| `uygulama/` → `Etkinlik`, `Satis`, `ornek_gise` | Kalıpları bir araya getiren veri sınıfları ve örnek veri. `BiletGisesi` aynı zamanda Adapter Client'ı ve Command Receiver'ıdır. |
| `odeme/yontemler.py` → `OdemeKaydi`, `NakitOdeme` | Ödeme kaydı veri sınıfı; nakit ödeme (hedef arayüzü doğrudan uygular, adaptör değildir). |
| `arayuz/` → `koltuk_haritasi`, demolar | Görünüm yardımcıları ve demolar. `KomutSatiriArayuzu` Command Client'ıdır ve Template Method raporlarını kullanır. |
| `salon/gezinti.py` → `GEZINME_SIRALARI`; `rapor/raporlar.py` → `RAPOR_BICIMLERI` | Menüde gösterilen seçenek sözlükleri (anahtar → açıklama / sınıf). |

## 9. API özeti

Bütün genel sınıflar, fonksiyonlar ve imzaları. Tutarlar `Decimal`, tarihler `datetime.date`.
Bütün fiyat sabitleri (`UCRET`, `ORAN`, `*_CARPANI`) `Decimal`'dir ve sınıf özniteliği olarak
**hesap anında** okunur (sınıfta değiştirilirse sonraki hesaplar yeni değeri kullanır;
sabitlenmiş `Satis.tutar` değişmez). `taban_fiyat` her zaman `Decimal` verilir.
Modül yolları `bilet_sistemi/` altındadır; her alt paket `__init__.py` içinde bu adları dışa aktarır
(ör. `from bilet_sistemi.salon import Koltuk`).

| Modül | Ad | İmza / alanlar |
| --- | --- | --- |
| `hatalar` | `BiletSistemiHatasi(Exception)` | Ortak ata. Alt sınıflar: `GecersizIslemHatasi`, `BulunamadiHatasi`, `GecersizSecimHatasi`, `OdemeReddedildiHatasi` |
| `para` | `yuvarla` | `yuvarla(tutar: Decimal) -> Decimal` (2 basamak, ROUND_HALF_UP) |
| `durum.durumlar` | `KoltukDurumu(ABC)` | `ad: str` (özellik), `musait_mi() -> bool`, `satilabilir_mi() -> bool`, `tut(koltuk)`, `sat(koltuk)`, `birak(koltuk)`, `iptal_et(koltuk)` |
| `durum.durumlar` | `BosDurum`, `TutulduDurum`, `SatildiDurum` | `KoltukDurumu`'nu uygular; `ad`: `"Boş"`, `"Tutuldu"`, `"Satıldı"` |
| `salon.koltuk` | `SalonBileseni(ABC)` | `ad: str` (özellik), `kapasite() -> int`, `bos_koltuk_sayisi() -> int`, `koltuklar() -> List[Koltuk]` |
| `salon.koltuk` | `Koltuk(SalonBileseni)` | `Koltuk(kod: str, sira_no: int, kategori: str = "standart")`; alanlar `kod`, `sira_no`, `kategori`; `ad` = `kod`; `durum_adi: str` (özellik); `musait_mi()`, `satilabilir_mi()`, `tut()`, `sat()`, `birak()`, `iptal_et()`, `durumu_degistir(yeni_durum)` |
| `salon.koltuk_grubu` | `KoltukGrubu(SalonBileseni, KoltukKoleksiyonu)` | `KoltukGrubu(ad: str, tur: str)`; `ekle(bilesen)`, `cikar(bilesen)`, `cocuklar() -> List[SalonBileseni]` (kopya), `koltuk_bul(kod) -> Optional[Koltuk]` (iterator ile), `olustur_iterator(sira: str = "sira") -> KoltukIteratoru` (bilinmeyen anahtar: `GecersizIslemHatasi("'{sira}' diye bir gezinme sırası yok.")`); `for k in grup` sıra sıra gezer |
| `salon.gezinti` | `KoltukIteratoru(ABC)` | `__iter__() -> self`, soyut `__next__() -> Koltuk` (bitince `StopIteration`), soyut `basa_don()` |
| `salon.gezinti` | `SiraSiraIteratoru`, `SahneyeYakinIteratoru`, `BosKoltukIteratoru` | `SiraSiraIteratoru(kok: SalonBileseni)`; `SahneyeYakinIteratoru(kok: SalonBileseni)`; `BosKoltukIteratoru(kaynak: KoltukIteratoru)` (yalnızca `musait_mi()` koltuklar) |
| `salon.gezinti` | `KoltukKoleksiyonu(ABC)`, `GEZINME_SIRALARI` | soyut `olustur_iterator(sira="sira")`, `__iter__()` = `olustur_iterator()`; `GEZINME_SIRALARI: Dict[str, str]` anahtarlar `sira`, `sahne`, `bos`, `bos_sahne` |
| `salon.koltuk_grubu` | `salon_olustur` | `salon_olustur(ad: str, bloklar: Dict[str, Tuple[int, int]], vip_bloklar: Iterable[str] = ()) -> KoltukGrubu` |
| `etkinlik.bilet` | `Bilet(ABC)` | `aciklama() -> str`, `fiyat() -> Decimal` |
| `etkinlik.bilet` | `EtkinlikBileti(Bilet, ABC)` | `EtkinlikBileti(etkinlik_adi: str, koltuk: Koltuk, taban_fiyat: Decimal, fiyat_stratejisi: Optional[FiyatStratejisi] = None)`; alanlar `etkinlik_adi`, `koltuk`, `taban_fiyat`, `fiyat_stratejisi` (yazılabilir; `None` → `StandartFiyat()`); soyut `tur_fiyati() -> Decimal`; `fiyat() = yuvarla(fiyat_stratejisi.uygula(tur_fiyati()))` |
| `etkinlik.bilet` | `KonserBileti`, `TiyatroBileti`, `KonferansBileti` | `EtkinlikBileti`'nden türer; sabitler: `KonserBileti.VIP_CARPANI = 2.0`, `TiyatroBileti.ON_SIRA_SINIRI = 3`, `TiyatroBileti.ON_SIRA_CARPANI = 1.25` |
| `etkinlik.olusturucu` | `EtkinlikOlusturucu(ABC)` | `EtkinlikOlusturucu(etkinlik_adi: str, taban_fiyat: Decimal)`; soyut `bilet_olustur(koltuk, fiyat_stratejisi=None) -> Bilet`; `bilet_sat(koltuk, fiyat_stratejisi=None) -> Bilet` (önce `bilet_olustur`, sonra `koltuk.sat()`) |
| `etkinlik.olusturucu` | `KonserOlusturucu`, `TiyatroOlusturucu`, `KonferansOlusturucu` | Yalnızca `bilet_olustur`'u yazar |
| `fiyat.strateji` | `FiyatStratejisi(ABC)` | `ad: str` (özellik), `uygula(tutar: Decimal) -> Decimal` |
| `fiyat.strateji` | `StandartFiyat`, `OgrenciIndirimi`, `ErkenKayitIndirimi`, `KurumsalIndirim` | `ErkenKayitIndirimi(etkinlige_kalan_gun: int)`; sabitler `ORAN` (0.30, 0.20, 0.15), `ErkenKayitIndirimi.GEREKEN_GUN = 30` |
| `ekstra.hizmet` | `EkstraHizmet(Bilet)` | `EkstraHizmet(bilet: Bilet)`; soyut `hizmet_adi: str` (özellik), soyut `hizmet_ucreti(ic_fiyat: Decimal) -> Decimal`; `aciklama()` = iç açıklama + ` + {hizmet_adi}` |
| `ekstra.hizmet` | `VipGiris`, `IptalSigortasi`, `Otopark` | Sabitler `VipGiris.UCRET = 150`, `Otopark.UCRET = 75`, `IptalSigortasi.ORAN = 0.10` |
| `odeme.yontemler` | `OdemeKaydi` (dataclass) | `OdemeKaydi(yontem: str, tutar: Decimal, referans: str, iade_edildi: bool = False)` |
| `odeme.yontemler` | `OdemeYontemi(ABC)` | `ad: str` (özellik), `odeme_al(tutar: Decimal, aciklama: str) -> OdemeKaydi`, `iade_et(kayit: OdemeKaydi)`; iade edilmiş kayıt yeniden iade edilemez (`GecersizIslemHatasi`) |
| `odeme.yontemler` | `NakitOdeme`, `KartPosAdaptoru`, `DijitalCuzdanAdaptoru` | `NakitOdeme()` (ad `Nakit`, referans `NAKIT-0001`…); `KartPosAdaptoru(istemci: KartPosClient)` (ad `Kredi kartı`, referans = işlem no `KP-000001`…); `DijitalCuzdanAdaptoru(api: DijitalCuzdanApi)` (ad `Dijital cüzdan`, referans = jeton `CZ-00001`…) |
| `odeme.harici` | `KartPosClient` | `KartPosClient(merchant_id: str, limit_minor: int = 2_000_000)` (örnek gişede `120_000`); `charge(amount_minor, currency, reference) -> dict` (`status`: `APPROVED`/`DECLINED`, `reason`: `LIMIT_EXCEEDED`, `INVALID_AMOUNT`, `UNSUPPORTED_CURRENCY`); `refund(transaction_id) -> dict` (`REFUNDED`/`ERROR`) |
| `odeme.harici` | `DijitalCuzdanApi`, `CuzdanHatasi` | `DijitalCuzdanApi(magaza_kodu: str, musteri_bakiyesi: str = "3000.00")`; `bakiye: str`; `islem_baslat(tutar_metin, aciklama) -> jeton`, `islem_onayla(jeton)`, `islem_geri_al(jeton)`; hatalar `CuzdanHatasi(kod)`: `YETERSIZ_BAKIYE`, `GECERSIZ_TUTAR`, `ISLEM_YOK`, … |
| `komut.komutlar` | `Komut(ABC)` | `aciklama: str` (özellik), `calistir()`, `geri_al()` |
| `komut.komutlar` | `SatinAlKomutu`, `KoltukTutKomutu`, `KoltukBirakKomutu`, `SatisIptalKomutu` | `SatinAlKomutu(gise, etkinlik_kodu, koltuk_kodu, tarife="standart", ekstralar=(), odeme="nakit")` (çalıştıktan sonra `satis` alanı); `KoltukTutKomutu(gise, etkinlik_kodu, koltuk_kodu)`; `KoltukBirakKomutu(gise, etkinlik_kodu, koltuk_kodu)`; `SatisIptalKomutu(gise, satis_no)` |
| `komut.komutlar` | `IslemYoneticisi` | `calistir(komut) -> Komut`, `geri_al() -> Komut`, `yinele() -> Komut`, `gecmis() -> List[Komut]`, `yinelenebilirler() -> List[Komut]` |
| `uygulama.etkinlik` | `Etkinlik` (dataclass) | `Etkinlik(kod, ad, tur, tarih: date, salon: KoltukGrubu, olusturucu: EtkinlikOlusturucu)`; `kalan_gun(bugun: date) -> int` |
| `uygulama.satis` | `Satis` (dataclass) | `Satis(no: int, etkinlik, koltuk, bilet: Bilet, tutar: Decimal, tarife: str, ekstralar: List[str] = [], iptal_edildi: bool = False, odeme: Optional[OdemeKaydi] = None, odeme_kodu: str = "nakit")` |
| `uygulama.gise` | `TARIFELER` | `OrderedDict[kod, (menü_adı, Callable[[Etkinlik, date], FiyatStratejisi])]`, K4 sırasıyla |
| `uygulama.gise` | `EKSTRALAR` | `OrderedDict[kod, (menü_adı, Type[EkstraHizmet])]`, K5 sırasıyla |
| `uygulama.gise` | `BiletGisesi` | `BiletGisesi(etkinlikler: Sequence[Etkinlik], bugun: Optional[date] = None, odeme_yontemleri: Optional[Dict[str, OdemeYontemi]] = None)` (verilmezse yalnızca `{"nakit": NakitOdeme()}`); `bugun` (özellik: verilen tarih, verilmediyse `date.today()`); `etkinlikler()`, `etkinlik_bul(kod)`, `koltuk_bul(etkinlik_kodu, koltuk_kodu)`, `odeme_yontemleri() -> List[Tuple[str, OdemeYontemi]]`, `odeme_yontemi_bul(kod) -> OdemeYontemi`, `satislar(iptaller_dahil=False)`, `satis_bul(no)`, `strateji_olustur(etkinlik, tarife)`, `ekstralari_dogrula(ekstralar)`, `ekstralari_ekle(bilet, ekstralar) -> Bilet`, `fiyat_teklifi(etkinlik_kodu, koltuk_kodu, tarife="standart", ekstralar=()) -> Bilet`, `satin_al(etkinlik_kodu, koltuk_kodu, tarife="standart", ekstralar=(), odeme="nakit") -> Satis`, `koltuk_tut(...) -> Koltuk`, `koltuk_birak(...) -> Koltuk`, `satis_iptal(no) -> Satis`, `satis_geri_yukle(no) -> Satis`, `yan_yana_bos_bul(etkinlik_kodu, adet: int) -> List[Koltuk]`, `toplam_ciro() -> Decimal`, `etkinlik_ozeti() -> List[Tuple[Etkinlik, int, Decimal]]` |
| `uygulama.ornek_veri` | `ornek_gise` | `ornek_gise(bugun: Optional[date] = None) -> BiletGisesi` |
| `rapor.raporlar` | `SatisRaporu(ABC)` | soyut `uzanti: str` (özellik); `olustur(gise) -> str` (şablon metot, `@final`); `dosyaya_yaz(gise, yol: Path) -> Path` (`@final`); soyut `baslik() -> List[str]`, `satis_satiri(satis) -> str`, `toplam_satirlari(bilet_sayisi: int, ciro: Decimal) -> List[str]`; kancalar `satis_dahil_mi(satis) -> bool` (True), `ozet_satirlari(gise) -> List[str]` ([]), `bos_rapor_satiri() -> Optional[str]` (None), `dosya_kodlamasi() -> str` ("utf-8") |
| `rapor.raporlar` | `MetinRaporu`, `CsvRaporu`, `MarkdownRaporu`, `RAPOR_BICIMLERI` | uzantılar `txt`, `csv`, `md`; `RAPOR_BICIMLERI: Dict[str, Tuple[str, Type[SatisRaporu]]]` anahtarlar `metin`, `csv`, `markdown` |
| `arayuz.cli` | `KomutSatiriArayuzu` | `KomutSatiriArayuzu(gise, girdi: Callable[[str], str] = input, cikti: Callable[[str], None] = print, rapor_klasoru: Optional[Path] = None)` (verilmezse çalışma klasörü); `islemler: IslemYoneticisi`; `calistir()` |
| `arayuz.cli` | `senaryo_girdisi` | `senaryo_girdisi(adimlar: Iterable[str], cikti=print) -> girdi`: dönen `girdi(soru)` cevapları sırayla verir, her seferinde `cikti(soru + cevap)` çağırır, cevaplar bitince `EOFError` fırlatır |
| `arayuz.gorunum` | `koltuk_haritasi` | `koltuk_haritasi(salon: KoltukGrubu) -> str` |
| `arayuz.demo` | `KULLANICI_SENARYOSU`, `kullanici_demosu`, `kalip_turu` | `kullanici_demosu(cikti=print, bugun: Optional[date] = None)`, `kalip_turu(cikti=print)` |
| `main.py` | `main()` | `--demo` ve `--kaliplar` seçenekleri (birbirini dışlar); seçeneksiz menü |
