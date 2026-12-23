# Test Dokümanı

Testler Python'un standart `unittest` modülüyle yazılmıştır; ek paket gerekmez.
Her tasarım kalıbının kendi test dosyası, ayrıca gişe (uçtan uca), arayüz ve kalıp yapısı
testleri vardır. Testler [GEREKSINIMLER.md](GEREKSINIMLER.md)'deki kuralları doğrular.

## 1. Bütün testleri çalıştırma

Proje klasörünün içindeyken:

```bash
python3 -m unittest -v
```

Beklenen sonucun sonu (süre değişebilir):

```
----------------------------------------------------------------------
Ran 169 tests in 0.030s

OK
```

`OK` yazısı bütün testlerin geçtiğini gösterir. Başarısız bir test olursa
`FAILED (failures=1)` gibi bir satır ve hatanın ayrıntısı yazılır.

## 2. Tek bir dosyayı veya testi çalıştırma

```bash
python3 -m unittest tests.test_durum -v                                   # yalnızca State testleri
python3 -m unittest tests.test_gise.SatisTestleri.test_tiyatro_ogrenci   # tek bir test
```

## 3. Test dosyaları

| Dosya | Kapsam | Test | Ne doğrulanıyor |
| --- | --- | --- | --- |
| `tests/test_durum.py` | State | 10 | Boş → Tutuldu → Satıldı geçişleri; `satilabilir_mi`; geçersiz işlemlerin `GecersizIslemHatasi` vermesi |
| `tests/test_salon.py` | Composite | 9 | Kapasite ve boş koltuğun her seviyede toplanması; tek koltuk ile grubun aynı arayüzü kullanması; ekleme ve çıkarma; grubun kendi içine ve aynı bileşenin iki kez eklenememesi |
| `tests/test_etkinlik.py` | Factory Method | 6 | Her oluşturucunun kendi bilet türünü üretmesi; konser, tiyatro, konferans fiyat kuralları; satılmış koltuğa bilet verilmemesi |
| `tests/test_fiyat.py` | Strategy | 8 | Dört tarife; stratejinin tür fiyatından sonra uygulanması; çalışma anında değiştirilmesi |
| `tests/test_ekstra.py` | Decorator | 8 | Ekstraların fiyata ve açıklamaya eklenmesi; iç içe ve tekrarlı sarma; sarma sırasının etkisi; indirimin ekstralara uygulanmaması; 40 katmanlı sarmanın doğru ve hızlı hesaplanması |
| `tests/test_odeme.py` | Adapter | 12 | TL'nin kuruşa çevrilmesi; kart limiti ve cüzdan bakiyesi reddinin `OdemeReddedildiHatasi`'na çevrilmesi; iki adımlı cüzdan akışının tek çağrıda tamamlanması; iade ve ikinci iadenin reddi; bütün yöntemlerin aynı arayüzle kullanılması; uyarlanan kütüphanelerin hedef arayüzü uygulamaması |
| `tests/test_komut.py` | Command | 15 | Her komutun çalışması ve geri alınması; satın almayı geri almanın ödemeyi iade edip tutulmuş koltuğu geri tutması; iptali geri almanın aynı satışı geri getirmesi; işlem yöneticisinin geçmiş, geri al, yinele kuralları; satın alma ve iptal zincirinin geri alınıp yinelenmesi; başarısız komut ve başarısız geri almanın geçmişi bozmaması |
| `tests/test_gezinti.py` | Iterator | 12 | Sıra sıra, sahneye en yakın ve boş koltuk iteratörlerinin gezme sırası; `for` döngüsünün varsayılan iterator'ı kullanması; tükenince `StopIteration`; `basa_don`; iki iterator'ın birbirinden bağımsız ilerlemesi; bilinmeyen sıranın hata vermesi |
| `tests/test_rapor.py` | Template Method | 9 | Üç biçimin çıktısı; CSV'nin geçerli ve virgüllü alanlarda doğru olması; Markdown'ın kancayla iptalleri gizlemesi; toplamın her biçimde aynı olması; boş rapor kancası; şablon metodun adımları sabit sırayla çağırması; dosya kodlaması kancası (CSV'de BOM) |
| `tests/test_gise.py` | Uygulama (uçtan uca) | 42 | Örnek veri; satış, fiyat teklifi, tutma/bırakma, iptal, rapor; yan yana boş koltuk arama (dolu/tutulan koltuğun grubu bölmesi, sıra sonunu aşmama, arka sıraya geçme); ödeme yöntemleri, reddedilen ödemede koltuğun satılmaması, satılmış koltuk için alınan ödemenin iadesi; satış tutarının sabit kalması; geçmiş etkinliğe satış engeli; hata türleri |
| `tests/test_arayuz.py` | Arayüz | 30 | Menü akışları (ödeme seçimi dahil), onay, hata mesajları, geri al / yinele / işlem geçmişi menüleri, yan yana koltuk bulma ve tutma, raporu dosyaya aktarma (CSV, klasörlü ad ve klasör adı reddi, var olan dosyayı onaysız ezmeme, yazılamayan dosyada çökmeme, ekran raporuyla aynılık), koltukları seçilen iterator sırasıyla listeleme, koltuk haritası, `--demo` ve `--kaliplar` senaryoları |
| `tests/test_kalip_yapisi.py` | Kalıp yapısı | 8 | Arayüzlerin soyut `abc.ABC` olması, somut sınıfların doğru arayüzden türemesi, şablon metodun alt sınıflarda yeniden yazılmaması, dokuz kalıbın bütün rol yorumlarının kodda bulunması |
| **Toplam** | | **169** | |

## 4. Örnek senaryolar ve beklenen değerler

Testlerdeki hesaplar, sonuçları elle kontrol edebilmeniz için (program tutarları noktalı yazar: `1045.00`):

| Senaryo | Hesap | Beklenen |
| --- | --- | --- |
| Konser, standart koltuk | 500 | 500,00 TL |
| Konser, VIP koltuk | 500 × 2 | 1000,00 TL |
| Konser VIP, erken kayıt, VIP giriş + sigorta | ((500 × 2 × 0,80) + 150) × 1,10 | 1045,00 TL |
| Tiyatro 2. sıra, öğrenci | 300 × 1,25 × 0,70 | 262,50 TL |
| Tiyatro 2. sıra, erken kayıt (20 gün kala, indirim yok) | 300 × 1,25 | 375,00 TL |
| Konferans, kurumsal + otopark | 200 × 0,85 + 75 | 245,00 TL |
| Sigorta en dışta: Sigorta(VIP(500 TL)) | (500 + 150) × 1,10 | 715,00 TL |
| Sigorta içte: VIP(Sigorta(500 TL)) | 500 × 1,10 + 150 | 700,00 TL |
| `--demo` senaryosu raporda toplam ciro | 262,50 + 245,00 (1045,00 iptal) | 507,50 TL |
| Cüzdanla 245,00 TL ödeme sonrası bakiye | 3000,00 − 245,00 | 2755,00 TL |
| Kart ödemesi 1045,00 TL | kuruş olarak | 104500 |

## 5. Elle (manuel) test senaryosu

`python3 main.py` ile:

1. `1` → üç etkinlik listelenir.
2. `4`, `F1`, `A-1-5` → "A-1-5 koltuğu tutuldu."; `2`, `F1` → haritada `T` görünür.
3. `3`, `F1`, `A-1-5`, `4`, `2`, `3`, `E` → "Satış tamamlandı. Satış no: 1  Tutar: 245.00 TL  Ödeme: Dijital cüzdan (CZ-00001)".
4. `4`, `F1`, `A-1-5` → "Hata: A-1-5: satılmış koltuk tutulamaz."
5. `6`, `1` → satış iptal edilir ve "Ödeme iade edildi" yazılır; `7` → satış "İPTAL", toplam ciro 0.00 TL.
6. `8` → "Geri alındı: Satış iptali: satış 1" (satış yeniden geçerli); `10` → işlem geçmişi; `9` → "Yinelendi: Satış iptali: satış 1".
7. `11`, `F1`, `3`, `E` → "Sahneye en yakın yan yana 3 boş koltuk: A-1-1, A-1-2, A-1-3" ve "3 koltuk tutuldu."; `2`, `F1` → haritada üç `T`.
8. `12`, `2`, (boş) → "Rapor kaydedildi: satis_raporu.csv"; dosya Excel'de Türkçe karakterlerle açılır.
9. `13`, `K1`, `2` → K1 koltukları önce bütün 1. sıralar (A-1-1 … A-1-10, B-1-1 …) olacak şekilde listelenir.
10. `0` → "Güle güle!"

## 6. Yeni test eklemek

1. İlgili `tests/test_*.py` dosyasını açın.
2. Sınıfın içine adı `test_` ile başlayan bir metot ekleyin.
3. `self.assertEqual`, `self.assertTrue` veya `self.assertRaises` ile beklenen sonucu yazın.
4. `python3 -m unittest -v` ile çalıştırın.
