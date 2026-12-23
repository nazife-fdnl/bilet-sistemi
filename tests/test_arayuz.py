"""Arayüz testleri: menü, koltuk haritası ve hazır senaryolar."""

import tempfile
import unittest
from datetime import date
from pathlib import Path
from typing import List, Optional

from bilet_sistemi.arayuz import (
    KomutSatiriArayuzu,
    kalip_turu,
    koltuk_haritasi,
    kullanici_demosu,
    senaryo_girdisi,
)
from bilet_sistemi.salon import salon_olustur
from bilet_sistemi.uygulama import ornek_gise

BUGUN = date(2026, 11, 24)


def calistir(adimlar: List[str], rapor_klasoru: Optional[Path] = None):
    """Arayüzü verilen cevaplarla çalıştırır; (gişe, tüm çıktı) döndürür."""
    satirlar: List[str] = []
    gise = ornek_gise(BUGUN)
    KomutSatiriArayuzu(gise, senaryo_girdisi(adimlar, satirlar.append), satirlar.append,
                       rapor_klasoru=rapor_klasoru).calistir()
    return gise, "\n".join(satirlar)


class KoltukHaritasiTestleri(unittest.TestCase):

    def test_harita_durum_simgelerini_gosterir(self) -> None:
        salon = salon_olustur("Test", {"A": (1, 3)})
        salon.koltuk_bul("A-1-2").tut()
        salon.koltuk_bul("A-1-3").sat()
        harita = koltuk_haritasi(salon)
        self.assertIn("boş 1 / 3", harita)
        satir = [s for s in harita.splitlines() if s.strip().startswith("A-1")][0]
        self.assertEqual(satir.split()[1:], [".", "T", "X"])


class MenuTestleri(unittest.TestCase):

    def test_cikis(self) -> None:
        _, cikti = calistir(["0"])
        self.assertIn("Güle güle!", cikti)

    def test_girdi_bitince_program_kapanir(self) -> None:
        _, cikti = calistir([])
        self.assertIn("Güle güle!", cikti)

    def test_etkinlik_listesi(self) -> None:
        _, cikti = calistir(["1", "0"])
        for metin in ("Rock Gecesi", "Hamlet", "Yazılım Mimarisi Zirvesi"):
            self.assertIn(metin, cikti)

    def test_bilet_satin_alma_akisi(self) -> None:
        gise, cikti = calistir(["3", "K1", "B-1-3", "3", "1,3", "2", "E", "0"])
        self.assertIn("Tutar : 1045.00 TL", cikti)
        self.assertIn("Satış tamamlandı. Satış no: 1  Tutar: 1045.00 TL  Ödeme: Kredi kartı (KP-000001)", cikti)
        self.assertEqual(gise.koltuk_bul("K1", "B-1-3").durum_adi, "Satıldı")

    def test_onaylanmayan_satis_yapilmaz(self) -> None:
        gise, cikti = calistir(["3", "K1", "A-1-1", "1", "", "1", "H", "0"])
        self.assertIn("Satın alma iptal edildi.", cikti)
        self.assertEqual(gise.satislar(), [])
        self.assertEqual(gise.koltuk_bul("K1", "A-1-1").durum_adi, "Boş")

    def test_tut_ve_birak(self) -> None:
        gise, cikti = calistir(["4", "F1", "A-1-5", "5", "F1", "A-1-5", "0"])
        self.assertIn("A-1-5 koltuğu tutuldu.", cikti)
        self.assertIn("A-1-5 koltuğu bırakıldı", cikti)
        self.assertEqual(gise.koltuk_bul("F1", "A-1-5").durum_adi, "Boş")

    def test_iptal_ve_rapor(self) -> None:
        _, cikti = calistir(["3", "T1", "P-2-4", "2", "", "3", "E", "6", "1", "7", "0"])
        self.assertIn("1 numaralı satış iptal edildi", cikti)
        self.assertIn("Ödeme iade edildi: Dijital cüzdan (CZ-00001), 262.50 TL", cikti)
        self.assertIn("İPTAL", cikti)
        self.assertIn("Toplam ciro: 0.00 TL", cikti)

    def test_hatalar_programi_durdurmaz(self) -> None:
        _, cikti = calistir(["99", "2", "X9", "3", "K1", "A-1-1", "7", "0"])
        self.assertIn("Geçersiz seçim", cikti)
        self.assertIn("Hata: 'X9' kodlu etkinlik yok.", cikti)
        self.assertIn("Hata: 1-4 arası bir tarife numarası girin.", cikti)
        self.assertIn("Güle güle!", cikti)

    def test_gecersiz_ekstra_numarasi(self) -> None:
        gise, cikti = calistir(["3", "K1", "A-1-1", "1", "1,7", "0"])
        self.assertIn("Hata: '7' geçerli bir ekstra numarası değil.", cikti)
        self.assertEqual(gise.satislar(), [])

    def test_rakam_benzeri_karakterler_programi_cokertmez(self) -> None:
        _, cikti = calistir(["6", "²", "3", "K1", "A-1-1", "²", "0"])
        self.assertIn("Hata: Satış numarası bir sayı olmalı.", cikti)
        self.assertIn("Hata: 1-4 arası bir tarife numarası girin.", cikti)
        self.assertIn("Güle güle!", cikti)

    def test_satilmis_koltuk_icin_teklif_verilmez(self) -> None:
        gise, cikti = calistir(["3", "K1", "A-1-1", "1", "", "1", "E",
                                "3", "K1", "A-1-1", "0"])
        self.assertIn("Hata: A-1-1: koltuk satılamaz (durum: Satıldı).", cikti)
        self.assertEqual(cikti.count("Tutar : "), 1)
        self.assertEqual(len(gise.satislar()), 1)

    def test_gecersiz_odeme_numarasi_satis_yapmaz(self) -> None:
        gise, cikti = calistir(["3", "K1", "A-1-1", "1", "", "9", "0"])
        self.assertIn("Hata: 1-3 arası bir ödeme yöntemi numarası girin.", cikti)
        self.assertEqual(gise.satislar(), [])
        self.assertEqual(gise.koltuk_bul("K1", "A-1-1").durum_adi, "Boş")

    def test_geri_al_yinele_ve_gecmis(self) -> None:
        gise, cikti = calistir(["4", "F1", "A-1-5", "10", "8", "9", "8", "10", "0"])
        self.assertIn("1. Koltuk tutma: F1 A-1-5", cikti)
        self.assertIn("Geri alındı: Koltuk tutma: F1 A-1-5", cikti)
        self.assertIn("Yinelendi: Koltuk tutma: F1 A-1-5", cikti)
        self.assertIn("Geri alınanlar (yinelenebilir):\n  - Koltuk tutma: F1 A-1-5", cikti)
        self.assertEqual(gise.koltuk_bul("F1", "A-1-5").durum_adi, "Boş")

    def test_satin_almayi_geri_almak_odemeyi_iade_eder(self) -> None:
        gise, cikti = calistir(["3", "K1", "A-1-1", "1", "", "2", "E", "8", "7", "0"])
        self.assertIn("Geri alındı: Satın alma: satış 1, Rock Gecesi A-1-1, 500.00 TL (Kredi kartı)", cikti)
        satis = gise.satis_bul(1)
        self.assertTrue(satis.iptal_edildi)
        self.assertTrue(satis.odeme.iade_edildi)
        self.assertIn("Toplam ciro: 0.00 TL", cikti)

    def test_bos_gecmiste_geri_al_ve_yinele_hata_verir(self) -> None:
        _, cikti = calistir(["8", "9", "10", "0"])
        self.assertIn("Hata: Geri alınacak işlem yok.", cikti)
        self.assertIn("Hata: Yinelenecek işlem yok.", cikti)
        self.assertIn("Henüz işlem yok.", cikti)

    def test_basarisiz_islem_gecmise_yazilmaz(self) -> None:
        _, cikti = calistir(["5", "K1", "A-1-1", "10", "0"])
        self.assertIn("Hata: A-1-1: boş koltuk bırakılamaz", cikti)
        self.assertIn("Henüz işlem yok.", cikti)

    def test_satis_numarasi_sayi_olmali(self) -> None:
        _, cikti = calistir(["6", "abc", "0"])
        self.assertIn("Hata: Satış numarası bir sayı olmalı.", cikti)


class YanYanaVeDisaAktarmaMenuTestleri(unittest.TestCase):

    def test_yan_yana_bulunan_koltuklar_tutulur_ve_geri_alinabilir(self) -> None:
        gise, cikti = calistir(["11", "K1", "2", "E", "8", "0"])
        self.assertIn("Sahneye en yakın yan yana 2 boş koltuk: A-1-1, A-1-2", cikti)
        self.assertIn("2 koltuk tutuldu.", cikti)
        self.assertIn("Geri alındı: Koltuk tutma: K1 A-1-2", cikti)
        self.assertEqual(gise.koltuk_bul("K1", "A-1-1").durum_adi, "Tutuldu")
        self.assertEqual(gise.koltuk_bul("K1", "A-1-2").durum_adi, "Boş")

    def test_yan_yana_onaylanmazsa_koltuk_tutulmaz(self) -> None:
        gise, _ = calistir(["11", "K1", "2", "H", "0"])
        self.assertEqual(gise.koltuk_bul("K1", "A-1-1").durum_adi, "Boş")

    def test_yan_yana_gecersiz_ve_bulunamayan_sayi(self) -> None:
        _, cikti = calistir(["11", "K1", "iki", "11", "K1", "99", "0"])
        self.assertIn("Hata: Kişi sayısı bir sayı olmalı.", cikti)
        self.assertIn("Hata: Rock Gecesi: yan yana 99 boş koltuk yok.", cikti)

    def test_rapor_csv_olarak_dosyaya_aktarilir(self) -> None:
        with tempfile.TemporaryDirectory() as klasor:
            _, cikti = calistir(["3", "K1", "A-1-1", "1", "", "1", "E", "12", "2", "", "0"], Path(klasor))
            dosya = Path(klasor) / "satis_raporu.csv"
            self.assertTrue(dosya.exists())
            icerik = dosya.read_text(encoding="utf-8-sig")
        self.assertIn("Rapor kaydedildi: satis_raporu.csv (3 satır)", cikti)
        self.assertIn("1,K1,Rock Gecesi,A-1-1", icerik)

    def test_dosya_adi_klasor_iceremez(self) -> None:
        with tempfile.TemporaryDirectory() as klasor:
            _, cikti = calistir(["12", "1", "../disari.txt", "0"], Path(klasor))
            self.assertEqual(list(Path(klasor).iterdir()), [])
        self.assertIn("Hata: Dosya adı klasör içermemeli", cikti)

    def test_klasor_adi_ve_nokta_reddedilir_program_cokmez(self) -> None:
        with tempfile.TemporaryDirectory() as klasor:
            (Path(klasor) / "alt").mkdir()
            _, cikti = calistir(["12", "1", "alt", "12", "1", "..", "1", "0"], Path(klasor))
        self.assertIn("Hata: 'alt' bir klasör; başka bir dosya adı girin.", cikti)
        self.assertIn("Hata: Dosya adı klasör içermemeli", cikti)
        self.assertIn("Etkinlikleri listele", cikti.split("Hata: Dosya adı klasör içermemeli")[-1])

    def test_var_olan_dosya_onaysiz_ezilmez(self) -> None:
        with tempfile.TemporaryDirectory() as klasor:
            dosya = Path(klasor) / "r.txt"
            dosya.write_text("eski", encoding="utf-8")
            _, cikti = calistir(["12", "1", "r.txt", "H", "0"], Path(klasor))
            self.assertEqual(dosya.read_text(encoding="utf-8"), "eski")
            self.assertIn("Rapor kaydedilmedi.", cikti)
            calistir(["12", "1", "r.txt", "E", "0"], Path(klasor))
            self.assertTrue(dosya.read_text(encoding="utf-8").startswith("No  Etkinlik"))

    def test_yazilamayan_dosya_hata_olarak_bildirilir(self) -> None:
        _, cikti = calistir(["12", "1", "r.txt", "0"], Path("/olmayan/klasor"))
        self.assertIn("Hata: Dosya yazılamadı:", cikti)
        self.assertTrue(cikti.rstrip().endswith("Güle güle!"))

    def test_koltuklar_secilen_iterator_sirasiyla_listelenir(self) -> None:
        _, cikti = calistir(["3", "K1", "A-1-1", "1", "", "1", "E", "13", "K1", "4", "0"])
        self.assertIn("Rock Gecesi - Yalnızca boş koltuklar (sahneye en yakından): 55 koltuk", cikti)
        satir = [s for s in cikti.splitlines() if s.startswith("  A-1-2")][0]
        self.assertEqual(satir.split()[:3], ["A-1-2", "A-1-3", "A-1-4"])

    def test_ekrandaki_rapor_metin_sablonunu_kullanir(self) -> None:
        with tempfile.TemporaryDirectory() as klasor:
            _, cikti = calistir(["7", "12", "1", "r.txt", "0"], Path(klasor))
            dosya = (Path(klasor) / "r.txt").read_text(encoding="utf-8")
        self.assertIn(dosya.rstrip(), cikti)


class DemoTestleri(unittest.TestCase):

    def test_kullanici_demosu_hatasiz_tamamlanir(self) -> None:
        satirlar: List[str] = []
        kullanici_demosu(satirlar.append, bugun=BUGUN)
        cikti = "\n".join(satirlar)
        self.assertIn("Satış tamamlandı. Satış no: 3", cikti)
        self.assertIn("Hata: B-1-3: satılmış koltuk tutulamaz.", cikti)
        self.assertIn("Toplam ciro: 507.50 TL", cikti)
        self.assertIn("Geri alındı: Satış iptali: satış 1", cikti)
        self.assertIn("Yinelendi: Satış iptali: satış 1", cikti)
        self.assertIn("Sahneye en yakın yan yana 3 boş koltuk: A-1-1, A-1-2, A-1-3", cikti)
        self.assertIn("3 koltuk tutuldu.", cikti)
        self.assertIn("Rock Gecesi - Yalnızca boş koltuklar (sahneye en yakından): 53 koltuk", cikti)
        self.assertIn("Rapor kaydedildi: satis_raporu.md", cikti)
        self.assertTrue(cikti.rstrip().endswith("Güle güle!"))

    def test_kalip_turu_hatasiz_tamamlanir(self) -> None:
        satirlar: List[str] = []
        kalip_turu(satirlar.append)
        cikti = "\n".join(satirlar)
        self.assertIn("Toplam: 797.50 TL", cikti)
        self.assertIn("=== 7. Ödeme sağlayıcıları (Adapter) ===", cikti)
        self.assertIn("odeme_al(500.00) -> KP-000001, iade_et -> iade edildi: True", cikti)
        self.assertIn("=== 8. Geri al / yinele (Command) ===", cikti)
        self.assertIn("geri alındı; koltuk: Tutuldu, ödeme iade: True", cikti)
        self.assertIn("Salon(Kültür Merkezi, 49/52 boş)", cikti)
        self.assertIn("=== 9. Salonu farklı sıralarla gezmek (Iterator) ===", cikti)
        self.assertIn("olustur_iterator('sahne'): A-1-1, A-1-2, A-1-3, A-1-4, A-1-5, A-1-6, A-1-7, A-1-8, "
                      "B-1-1, B-1-2", cikti)
        self.assertIn("yan_yana_bos_bul('F1', 3) -> A-1-6, A-1-7, A-1-8", cikti)
        self.assertIn("=== 10. Satış raporunu dışa aktarmak (Template Method) ===", cikti)
        self.assertIn("**Toplam:** 2 bilet", cikti)


if __name__ == "__main__":
    unittest.main()
