# Etkinlik Bilet Satış ve Rezervasyon Sistemi

Depo: <https://github.com/nazife-fdnl/bilet-sistemi>

Konser, tiyatro ve konferans etkinlikleri için menülü bir **bilet gişesi** uygulaması:
salon ve koltuk haritası, koltuk tutma ve bırakma, tarife ve ekstra hizmet seçerek bilet
satışı, nakit, kredi kartı veya dijital cüzdanla ödeme, satış iptali ve iade, işlemleri geri
alma ve yineleme, yan yana boş koltuk arama, satış raporu ve raporu metin, CSV veya
Markdown dosyasına aktarma. Yazılım Tasarım Kalıpları dersi dönem projesidir.

Sistem dokuz GoF tasarım kalıbıyla geliştirilmiştir: yaratımsal grupta **Factory Method**,
yapısal grupta **Composite**, **Decorator** ve **Adapter**, davranışsal grupta **Strategy**,
**State**, **Command**, **Iterator** ve **Template Method**. Eğitmenin iki genişletme ödeviyle
(Aralık 2026) eklenenler: Adapter ve Command ([docs/GENISLETME.md](docs/GENISLETME.md)),
Iterator ve Template Method ([docs/GENISLETME-2.md](docs/GENISLETME-2.md)).
Kalıplar çerçeve veya kütüphane desteği olmadan elle yazılmış, arayüzler `abc.ABC` ile
açıkça tanımlanmış, her rol kodda `# [Kalıp kalıbı] Rol: RolAdı` yorumuyla işaretlenmiştir.

## Hızlı başlangıç

```bash
python3 main.py              # menülü uygulama
python3 main.py --demo       # hazır kullanıcı senaryosu
python3 main.py --kaliplar   # dokuz kalıbı tek tek gösteren tur
python3 -m unittest -v       # 165 test
```

Gereksinim: Python 3.9 veya üstü. Ek paket gerekmez.

## Dokümanlar

| Doküman | İçerik |
| --- | --- |
| [docs/GEREKSINIMLER.md](docs/GEREKSINIMLER.md) | Bütün iş kuralları, fiyat hesapları, hata ve arayüz metinleri, gereksinim → test eşlemesi |
| [docs/TASARIM.md](docs/TASARIM.md) | Katmanlar, kalıp haritası, her kalıbın problemi, UML sınıf diyagramı, alternatifi ve bedeli; sıralama diyagramı; kapsam değişiklikleri kaydı; bütün sınıfların imzaları (API özeti) |
| [docs/GENISLETME.md](docs/GENISLETME.md) | 1. genişletme ödevi: eklenen özellikler, Command ve Adapter'ın seçilme nedeni, karıştırılabilecek kalıplardan ayrımı |
| [docs/GENISLETME-2.md](docs/GENISLETME-2.md) | 2. genişletme ödevi: eklenen özellikler, Iterator ve Template Method'un seçilme nedeni, karıştırılabilecek kalıplardan ayrımı |
| [docs/KURULUM.md](docs/KURULUM.md) | Kurulum, çalıştırma, sık görülen sorunlar |
| [docs/TEST.md](docs/TEST.md) | Testlerin çalıştırılması, test dosyaları, örnek hesaplar |

## Kalıp haritası

| Kalıp | Grup | Çözdüğü problem | Roller → Sınıflar |
| --- | --- | --- | --- |
| **Factory Method** | Yaratımsal | Konser, tiyatro ve konferans biletlerinin fiyat kuralları farklı; satış kodu somut bilet sınıflarını bilmeden doğru bileti üretmeli. | Product → `Bilet` · ConcreteProduct → `KonserBileti`, `TiyatroBileti`, `KonferansBileti` · Creator → `EtkinlikOlusturucu` · ConcreteCreator → `KonserOlusturucu`, `TiyatroOlusturucu`, `KonferansOlusturucu` |
| **Composite** | Yapısal | Salon → blok → sıra → koltuk ağacında kapasite ve boş koltuk her seviyeye aynı şekilde sorulabilmeli. | Component → `SalonBileseni` · Leaf → `Koltuk` · Composite → `KoltukGrubu` |
| **Decorator** | Yapısal | VIP giriş, otopark ve iptal sigortası istenen sayıda ve sırada eklenebilmeli; her kombinasyon için sınıf yazılmamalı. | Component → `Bilet` · ConcreteComponent → `KonserBileti`, `TiyatroBileti`, `KonferansBileti` · Decorator → `EkstraHizmet` · ConcreteDecorator → `VipGiris`, `IptalSigortasi`, `Otopark` |
| **Strategy** | Davranışsal | Öğrenci, erken kayıt ve kurumsal indirimler `if/elif` yerine satış anında seçilebilmeli. | Strategy → `FiyatStratejisi` · ConcreteStrategy → `StandartFiyat`, `OgrenciIndirimi`, `ErkenKayitIndirimi`, `KurumsalIndirim` · Context → `EtkinlikBileti` |
| **State** | Davranışsal | Tut, sat, bırak, iptal işlemleri koltuğun durumuna göre değişir; kurallar dağınık `if` yerine durum sınıflarında olmalı. | State → `KoltukDurumu` · ConcreteState → `BosDurum`, `TutulduDurum`, `SatildiDurum` · Context → `Koltuk` |
| **Adapter** | Yapısal | Kart ve cüzdan sağlayıcılarının değiştirilemeyen, farklı arayüzlü kütüphaneleri (kuruş + sözlük; iki adımlı başlat-onayla) tek ödeme arayüzüyle kullanılmalı. | Target → `OdemeYontemi` · Adapter → `KartPosAdaptoru`, `DijitalCuzdanAdaptoru` · Adaptee → `KartPosClient`, `DijitalCuzdanApi` · Client → `BiletGisesi` |
| **Command** | Davranışsal | Satış, koltuk tutma/bırakma ve iptal geri alınabilmeli, yinelenebilmeli ve geçmişte görülebilmeli. | Command → `Komut` · ConcreteCommand → `SatinAlKomutu`, `KoltukTutKomutu`, `KoltukBirakKomutu`, `SatisIptalKomutu` · Invoker → `IslemYoneticisi` · Receiver → `BiletGisesi` · Client → `KomutSatiriArayuzu` |
| **Iterator** | Davranışsal | Salon ağacındaki koltuklar, ağacın yapısını bilmeden farklı sıralarla (sıra sıra, sahneye en yakından, yalnızca boşlar) gezilebilmeli; yan yana boş koltuk arama bunun üstüne kurulmalı. | Iterator → `KoltukIteratoru` · ConcreteIterator → `SiraSiraIteratoru`, `SahneyeYakinIteratoru`, `BosKoltukIteratoru` · Aggregate → `KoltukKoleksiyonu` · ConcreteAggregate → `KoltukGrubu` |
| **Template Method** | Davranışsal | Satış raporu düz metin, CSV ve Markdown olarak üretilebilmeli; adımların sırası (başlık → satırlar → özet → toplam) tek yerde kalmalı, biçimler yalnızca adımları yazmalı. | AbstractClass → `SatisRaporu` (şablon metot `olustur`) · ConcreteClass → `MetinRaporu`, `CsvRaporu`, `MarkdownRaporu` |

Dosyalar, alternatifler, bedeller ve diyagramlar: [docs/TASARIM.md](docs/TASARIM.md).

## Örnek oturum (kısaltılmış)

```
Seçiminiz: 3
Etkinlik kodu (ör. K1): K1
Açıkhava Sahnesi  |  boş 56 / 56
Blok B (vip)  boş 16 / 16
         1  2  3  4  5  6  7  8
  B-1    .  .  .  .  .  .  .  .
Koltuk kodu (ör. A-1-5): B-1-3
Tarife no: 3
Ekstra no(lar): 1,3

Bilet : Konser: Rock Gecesi | Koltuk B-1-3 (vip) + VIP giriş + İptal sigortası
Tutar : 1045.00 TL

Ödeme yöntemi:
  1) Nakit
  2) Kredi kartı
  3) Dijital cüzdan
Ödeme yöntemi no: 2
Onaylıyor musunuz? (E/H): E
Satış tamamlandı. Satış no: 1  Tutar: 1045.00 TL  Ödeme: Kredi kartı (KP-000001)
...
Seçiminiz: 8
Geri alındı: Satın alma: satış 1, Rock Gecesi B-1-3, 1045.00 TL (Kredi kartı)
...
Seçiminiz: 11
Etkinlik kodu (ör. K1): K1
Kaç kişilik koltuk aranıyor?: 3
Sahneye en yakın yan yana 3 boş koltuk: A-1-1, A-1-2, A-1-3
Bu koltuklar tutulsun mu? (E/H): E
3 koltuk tutuldu. Her biri 'Son işlemi geri al' ile tek tek bırakılabilir.
Seçiminiz: 12
Rapor biçimi no: 2
Dosya adı (boş bırakılırsa satis_raporu.csv):
Rapor kaydedildi: satis_raporu.csv (3 satır)
```

## Proje yapısı

```
bilet-sistemi/
├── bilet_sistemi/
│   ├── durum/        State: koltuk durumları
│   ├── salon/        Composite: salon ağacı (Koltuk aynı zamanda State Context'i); Iterator: gezinti.py
│   ├── etkinlik/     Factory Method: biletler ve oluşturucular (EtkinlikBileti Strategy Context'i)
│   ├── fiyat/        Strategy: fiyat kuralları
│   ├── ekstra/       Decorator: ekstra hizmetler
│   ├── odeme/        Adapter: ödeme arayüzü, adaptörler, simüle sağlayıcı kütüphaneleri
│   ├── komut/        Command: gişe işlemi komutları ve işlem yöneticisi
│   ├── rapor/        Template Method: satış raporu iskeleti ve metin, CSV, Markdown biçimleri
│   ├── uygulama/     BiletGisesi (Adapter Client, Command Receiver), Etkinlik, Satis, örnek veri
│   ├── arayuz/       Menülü arayüz (Command Client), koltuk haritası, demolar
│   ├── hatalar.py    Ortak hata sınıfları
│   └── para.py       Decimal yuvarlama
├── tests/            165 unittest (her kalıp + gişe + arayüz + kalıp yapısı)
├── docs/             Gereksinim, tasarım, genişletme, kurulum, test dokümanları
└── main.py           Giriş noktası
```

## Kaynaklar

- Gamma, E., Helm, R., Johnson, R., Vlissides, J. — *Design Patterns: Elements of Reusable Object-Oriented Software* (Addison-Wesley, 1994). Kalıp ve rol adları (GoF).
- Freeman, E., Robson, E. — *Head First Design Patterns* (O'Reilly). Ders kitabı; kalıpların anlatımı için başvurulmuştur.
- Harici açık kaynak kütüphane kullanılmamıştır; yalnızca Python standart kütüphanesi (`abc`, `argparse`, `csv`, `dataclasses`, `datetime`, `decimal`, `pathlib`, `tempfile`, `typing`, `unittest`).

## Yapay zekâ kullanımı

Projede yapay zekâ asistanı **Claude** (Anthropic) kullanılmıştır. Asistanın katkısı:

- Konu ve kalıp seçimi: problem önerisi, beş kalıbın probleme eşlenmesi (Builder yerine Factory Method kararı dahil); genişletmelerde Command ve Adapter'ın, sonra Iterator ve Template Method'un seçilmesi.
- Kod: kalıp sınıfları (ödeme adaptörleri, komutlar, koltuk iteratörleri ve rapor biçimleri dahil), uygulama katmanı ve menülü arayüzün taslakları.
- Testler ve dokümanlar: birim testleri, gereksinim, tasarım, genişletme, kurulum ve test dokümanları.
- Gözden geçirme: ayrı yapay zekâ ajanlarıyla projenin dokümanlardan yeniden kurulması ve
  ders kriterlerine göre değerlendirilmesi; bulunan hatalar düzeltildi.

Kod tarafımdan incelenmiş ve çalıştırılmıştır.
