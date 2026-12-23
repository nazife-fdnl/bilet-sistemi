# Proje Genişletmesi 2: Iterator ve Template Method

Eğitmenin 20.12.2026 tarihli notu üzerine proje, Facade, Template, Iterator ve Composite
listesinden **Iterator** ve **Template Method** kalıplarıyla genişletilmiştir. Bu doküman ödeve
eklenen 1 sayfalık açıklamanın depodaki kopyasıdır. Ayrıntılı tasarım için
[TASARIM.md](TASARIM.md) bölüm 3.8 ve 3.9, değişiklik kaydı için bölüm 7 (Git etiketi
`genisletme-2`).

## Eklenen özellikler

- **Koltukları farklı sıralarla gezme ve yan yana boş koltuk bulma (Iterator).** Salon ağacı
  sıra sıra, sahneye en yakın sıralardan başlayarak veya yalnızca boş koltuklar gezilebilir.
  Görevli sırayı seçip koltukları listeler (menü 13). Bunun üstüne "Yan yana boş koltuk bul"
  özelliği eklendi (menü 11): kişi sayısı girilir,
  sistem aynı sırada ardışık boş koltukların sahneye en yakın olanını önerir, onaylanırsa
  koltuklar tutulur. Roller: Iterator `KoltukIteratoru`, ConcreteIterator `SiraSiraIteratoru`,
  `SahneyeYakinIteratoru` ve `BosKoltukIteratoru`, Aggregate `KoltukKoleksiyonu`,
  ConcreteAggregate `KoltukGrubu`.
- **Satış raporunu dosyaya aktarma (Template Method).** Rapor düz metin, CSV (Excel) veya
  Markdown olarak kaydedilir (menü 12); ekrandaki rapor da aynı şablondan çıkar. Adımların
  sırası (başlık → satış satırları → özet → toplam) ve toplam hesabı tek bir şablon metotta
  durur; biçimler yalnızca adımları yazar ve kancalarla farklılaşır (Markdown iptalleri
  gizler, CSV Excel için BOM'lu kaydedilir). Roller: AbstractClass `SatisRaporu` (şablon
  metot `olustur`), ConcreteClass `MetinRaporu`, `CsvRaporu`, `MarkdownRaporu`.

## Neden bu kalıplar?

Iterator olmasaydı her özellik salon ağacını kendi içinde iç içe döngülerle dolaşır, ağacın
yapısı bu kodlara dağılırdı; yan yana arama da kendi dolaşma kodunu yazardı. Şimdi gişe
yalnızca "boş koltukları sahneye yakından ver" der, ağacı hiç görmez. Python'un hazır
döngüleri yerine ayrı sınıflar yazıldı, çünkü iteratörler birbirini sarabiliyor (boş koltuk
filtresi her sıralamaya uygulanır) ve hepsi tek bir arayüzle kullanılıyor. Template Method
olmasaydı üç biçim için üç ayrı fonksiyon yazılır, adım sırası ve toplam kuralı üç yerde
tekrarlanırdı. **Composite** seçilmedi, çünkü projede zaten var (salon ağacı); Iterator onun
üstüne kuruldu. **Facade** seçilmedi, çünkü `BiletGisesi` alt sistemlere zaten tek giriş
noktasıdır; yeni bir Facade gerçek bir problem çözmezdi. Önceki `EtkinlikBileti.fiyat()`
yalnızca tek adımlı bir benzerlikti; tam Template Method (soyut adımlar, kancalar, değişmeyen
şablon) bu genişletmeyle eklendi.

## Karıştırılabilecek kalıplardan ayrım

| Karşılaştırma | Fark |
| --- | --- |
| Template Method – Strategy | Template Method **kalıtımla** çalışır: iskelet sabittir, alt sınıf yalnızca **adımları** yazar. Strategy **bileşimle** çalışır: **bütün algoritma** bir nesnedir ve çalışma anında takas edilir (projede indirim kuralları). |
| Template Method – Factory Method | Factory Method, adımlarından biri **nesne oluşturmak** olan özel bir Template Method'dur (projede `bilet_sat` → `bilet_olustur`). Rapor şablonu nesne üretmez, metin üretir. |
| Iterator – Composite | Composite ağacı **kurar** ve parçaya da bütüne de aynı soruyu sordurur; Iterator ağacın **elemanlarını sırayla verir** ve ağacın yapısını gizler. |
| Iterator – Visitor | Visitor her elemana **bir işlem uygular**; Iterator yalnızca **sırayı** belirler, işlemi iterator'ı kullanan kod yapar. |
| Filtreleyen iterator – Decorator | `BosKoltukIteratoru` başka bir iterator'ı aynı arayüzle sarar ama davranış eklemez, **eleman eler**; GoF'taki filtreleyen iterator örneğidir, bu yüzden ConcreteIterator rolündedir. |
