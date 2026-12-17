# Proje Genişletmesi: Command ve Adapter

Eğitmenin 14.12.2026 tarihli notu üzerine proje, Singleton, Factory, Command ve Adapter
listesinden **Command** ve **Adapter** kalıplarıyla genişletilmiştir. Bu doküman ödeve eklenen
1 sayfalık açıklamanın depodaki kopyasıdır. Kalıpların ayrıntılı tasarımı için
[TASARIM.md](TASARIM.md) bölüm 3.6 ve 3.7, değişiklik kaydı için bölüm 7.

## Eklenen özellikler

- **Ödeme entegrasyonu (Adapter).** Satışta nakit, kredi kartı (sanal POS) veya dijital cüzdanla
  ödeme alınır; ödeme reddedilirse koltuk satılmaz, iptal edilen satışın ödemesi aynı yöntemle
  iade edilir. Sağlayıcıların hazır kütüphaneleri değiştirilemez ve arayüzleri farklıdır: biri
  tutarı kuruş olarak alıp sonucu sözlükle döndürür, diğeri iki adımlı başlat-onayla akışı
  kullanır. Adaptörler ikisini de sistemin tek ödeme arayüzüne uydurur.
  Roller: Target `OdemeYontemi`, Adapter `KartPosAdaptoru` ve `DijitalCuzdanAdaptoru`,
  Adaptee `KartPosClient` ve `DijitalCuzdanApi`, Client `BiletGisesi`.
- **Geri al, yinele ve işlem geçmişi (Command).** Bilet satışı, koltuk tutma, koltuk bırakma ve
  satış iptali birer komut nesnesidir. Gişe görevlisi son işlemi geri alabilir (menü 8), geri
  aldığını yineleyebilir (9) ve işlem geçmişini görebilir (10); bir satışı geri almak ödemeyi de
  iade eder. Roller: Command `Komut`, ConcreteCommand `SatinAlKomutu`, `KoltukTutKomutu`,
  `KoltukBirakKomutu`, `SatisIptalKomutu`, Invoker `IslemYoneticisi`, Receiver `BiletGisesi`,
  Client `KomutSatiriArayuzu`.

## Neden bu kalıplar?

İki kalıp da projede gerçek bir problemi çözer. Adapter olmasaydı satış kodu her sağlayıcının
kütüphanesini tanımak, kuruş dönüşümünü ve hata çevirisini kendisi yapmak zorunda kalırdı;
yeni bir sağlayıcı eklemek satış kodunu değiştirirdi. Command olmasaydı her işlemin tersi menü
kodunda `if/elif` ile yazılır, işlem geçmişi ancak dağınık ve zor tutulurdu. İki kalıp birlikte de çalışır: satış
komutunu geri almak, ödemenin adaptör üzerinden iade edilmesini tetikler.
**Singleton** seçilmedi, çünkü projede tek örneği zorunlu kılan bir kaynak yok ve küresel erişim
test edilebilirliği düşürürdü. **Factory** seçilmedi, çünkü projede Factory Method zaten kullanılıyor.

## Karıştırılabilecek kalıplardan ayrım

| Karşılaştırma | Fark |
| --- | --- |
| Adapter – Decorator | İkisi de nesneyi sarar. Decorator **aynı arayüzü korur** ve davranış ekler (projede bilete ekstra hizmet); Adapter **farklı bir arayüzü** beklenen arayüze **çevirir**. |
| Adapter – Facade | Facade bir alt sisteme **yeni ve basit** bir arayüz yazar; Adapter **var olan** bir hedef arayüze uyar. |
| Adapter – Proxy | Proxy sardığı nesneyle **aynı arayüzü** sunup erişimi denetler; arayüz dönüştürmez. |
| Adapter – Bridge | Bridge soyutlama ile gerçekleştirmeyi **baştan ayrı tasarlar**; Adapter **sonradan**, birbirine uymayan hazır arayüzleri buluşturur. |
| Command – Strategy | Strategy **aynı işin farklı algoritmasıdır** (indirim kuralları) ve geri alınmaz; Command **bir isteği** alıcısı ve parametreleriyle nesneye çevirir: istek saklanır, geçmişe yazılır, geri alınır. |
| Command – Memento | Memento geri almak için nesnenin **durumunu kopyalar**; Command **işlemin tersini çalıştırır** (satışı geri almak = iptal ve iade). |
