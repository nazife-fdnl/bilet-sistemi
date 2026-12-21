"""Uygulama katmanı testleri: BiletGisesi üzerinden uçtan uca satış işlemleri."""

import unittest
from datetime import date
from decimal import Decimal

from bilet_sistemi.hatalar import BulunamadiHatasi, GecersizIslemHatasi, GecersizSecimHatasi
from bilet_sistemi.uygulama import EKSTRALAR, TARIFELER, BiletGisesi, ornek_gise

BUGUN = date(2026, 11, 24)


class OrnekVeriTestleri(unittest.TestCase):

    def setUp(self) -> None:
        self.gise = ornek_gise(BUGUN)

    def test_uc_etkinlik_ve_kapasiteleri(self) -> None:
        ozet = {e.kod: (e.tur, e.salon.kapasite()) for e in self.gise.etkinlikler()}
        self.assertEqual(ozet, {"K1": ("Konser", 56), "T1": ("Tiyatro", 48), "F1": ("Konferans", 50)})

    def test_kalan_gunler(self) -> None:
        kalan = {e.kod: e.kalan_gun(BUGUN) for e in self.gise.etkinlikler()}
        self.assertEqual(kalan, {"K1": 45, "T1": 20, "F1": 60})

    def test_tarife_ve_ekstra_kodlari(self) -> None:
        self.assertEqual(list(TARIFELER), ["standart", "ogrenci", "erken", "kurumsal"])
        self.assertEqual(list(EKSTRALAR), ["vip", "otopark", "sigorta"])


class SatisTestleri(unittest.TestCase):

    def setUp(self) -> None:
        self.gise = ornek_gise(BUGUN)

    def test_satin_al_koltugu_satar_ve_kayit_olusturur(self) -> None:
        satis = self.gise.satin_al("K1", "A-1-1")
        self.assertEqual(satis.no, 1)
        self.assertEqual(satis.tutar, Decimal("500.00"))
        self.assertEqual(satis.tarife, "Standart")
        self.assertEqual(satis.koltuk.durum_adi, "Satıldı")
        self.assertEqual(self.gise.etkinlik_bul("K1").salon.bos_koltuk_sayisi(), 55)

    def test_satis_numaralari_artarak_verilir(self) -> None:
        self.assertEqual(self.gise.satin_al("K1", "A-1-1").no, 1)
        self.assertEqual(self.gise.satin_al("T1", "P-1-1").no, 2)

    def test_kodlar_buyuk_kucuk_harf_ve_bosluk_duyarsizdir(self) -> None:
        satis = self.gise.satin_al(" k1 ", " a-1-1 ")
        self.assertEqual(satis.koltuk.kod, "A-1-1")

    def test_vip_erken_kayit_vip_giris_ve_sigorta(self) -> None:
        # 500 x 2 (VIP blok) = 1000; erken kayıt %20 -> 800; +150 VIP -> 950; sigorta %10 -> 1045
        satis = self.gise.satin_al("K1", "B-1-3", "erken", ["vip", "sigorta"])
        self.assertEqual(satis.tutar, Decimal("1045.00"))
        self.assertEqual(satis.ekstralar, ["vip", "sigorta"])
        self.assertTrue(satis.bilet.aciklama().endswith("+ VIP giriş + İptal sigortası"))

    def test_erken_kayit_otuz_gunden_az_kalan_etkinlikte_indirim_yapmaz(self) -> None:
        # Tiyatroya 20 gün var; 2. sıra ön sıra: 300 x 1.25 = 375
        self.assertEqual(self.gise.satin_al("T1", "P-2-1", "erken").tutar, Decimal("375.00"))

    def test_tiyatro_ogrenci(self) -> None:
        self.assertEqual(self.gise.satin_al("T1", "P-2-4", "ogrenci").tutar, Decimal("262.50"))

    def test_konferans_kurumsal_otopark(self) -> None:
        # 200 x 0.85 = 170; +75 otopark = 245
        self.assertEqual(self.gise.satin_al("F1", "A-1-5", "kurumsal", ["otopark"]).tutar, Decimal("245.00"))

    def test_satis_tutari_satis_aninda_sabitlenir(self) -> None:
        from bilet_sistemi.ekstra import VipGiris
        satis = self.gise.satin_al("K1", "A-1-2", "standart", ["vip"])
        self.assertEqual(satis.tutar, Decimal("650.00"))
        eski = VipGiris.UCRET
        try:
            VipGiris.UCRET = Decimal("200")  # sonradan fiyat değişikliği
            self.assertEqual(satis.tutar, Decimal("650.00"))
            self.assertEqual(self.gise.toplam_ciro(), Decimal("650.00"))
        finally:
            VipGiris.UCRET = eski

    def test_fiyat_teklifi_koltugu_degistirmez(self) -> None:
        teklif = self.gise.fiyat_teklifi("K1", "A-1-1", "ogrenci", ["otopark"])
        self.assertEqual(teklif.fiyat(), Decimal("425.00"))
        self.assertEqual(self.gise.koltuk_bul("K1", "A-1-1").durum_adi, "Boş")
        self.assertEqual(self.gise.satislar(), [])

    def test_tutulan_koltuk_satilabilir(self) -> None:
        self.gise.koltuk_tut("F1", "A-1-5")
        self.assertEqual(self.gise.koltuk_bul("F1", "A-1-5").durum_adi, "Tutuldu")
        self.gise.satin_al("F1", "A-1-5")
        self.assertEqual(self.gise.koltuk_bul("F1", "A-1-5").durum_adi, "Satıldı")

    def test_tutulan_koltuk_birakilabilir(self) -> None:
        self.gise.koltuk_tut("F1", "A-1-5")
        self.gise.koltuk_birak("F1", "A-1-5")
        self.assertEqual(self.gise.koltuk_bul("F1", "A-1-5").durum_adi, "Boş")

    def test_satilmis_koltuk_tekrar_satilamaz_ve_kayit_olusmaz(self) -> None:
        self.gise.satin_al("K1", "A-1-1")
        with self.assertRaises(GecersizIslemHatasi):
            self.gise.satin_al("K1", "A-1-1")
        self.assertEqual(len(self.gise.satislar()), 1)


class OdemeTestleri(unittest.TestCase):
    """Gişenin ödeme yöntemlerini Adapter üzerinden kullanması (Client rolü)."""

    def setUp(self) -> None:
        self.gise = ornek_gise(BUGUN)

    def test_ornek_gisede_uc_odeme_yontemi(self) -> None:
        self.assertEqual([(kod, y.ad) for kod, y in self.gise.odeme_yontemleri()],
                         [("nakit", "Nakit"), ("kart", "Kredi kartı"), ("cuzdan", "Dijital cüzdan")])

    def test_varsayilan_odeme_nakittir(self) -> None:
        satis = self.gise.satin_al("K1", "A-1-1")
        self.assertEqual((satis.odeme_kodu, satis.odeme.yontem), ("nakit", "Nakit"))
        self.assertEqual(satis.odeme.tutar, Decimal("500.00"))

    def test_kartla_odeme_kaydi_satisa_baglanir(self) -> None:
        satis = self.gise.satin_al("K1", "B-1-3", "erken", ["vip", "sigorta"], odeme="kart")
        self.assertEqual(satis.odeme.referans, "KP-000001")
        self.assertEqual(satis.odeme.tutar, satis.tutar)

    def test_cuzdanla_odeme_bakiyeden_duser(self) -> None:
        cuzdan = self.gise.odeme_yontemi_bul("cuzdan")
        self.gise.satin_al("F1", "A-1-5", "kurumsal", ["otopark"], odeme="cuzdan")
        self.assertEqual(cuzdan._api.bakiye, "2755.00")

    def test_iptal_odemeyi_ayni_yontemle_iade_eder(self) -> None:
        satis = self.gise.satin_al("F1", "A-1-5", odeme="cuzdan")
        cuzdan = self.gise.odeme_yontemi_bul("cuzdan")
        self.gise.satis_iptal(satis.no)
        self.assertTrue(satis.odeme.iade_edildi)
        self.assertEqual(cuzdan._api.bakiye, "3000.00")

    def test_reddedilen_odemede_koltuk_satilmaz(self) -> None:
        from bilet_sistemi.hatalar import OdemeReddedildiHatasi
        # Cüzdan bakiyesi 3000 TL; üç VIP bilet (1000'er) + VIP giriş sonrası bakiye yetmez.
        for kod in ("B-1-1", "B-1-2"):
            self.gise.satin_al("K1", kod, "standart", ["vip"], odeme="cuzdan")  # 1150 + 1150
        with self.assertRaises(OdemeReddedildiHatasi):
            self.gise.satin_al("K1", "B-1-3", "standart", ["vip"], odeme="cuzdan")
        self.assertEqual(self.gise.koltuk_bul("K1", "B-1-3").durum_adi, "Boş")
        self.assertEqual(len(self.gise.satislar()), 2)

    def test_satilmis_koltuk_icin_alinan_odeme_iade_edilir(self) -> None:
        self.gise.satin_al("K1", "A-1-1")
        kart = self.gise.odeme_yontemi_bul("kart")
        with self.assertRaises(GecersizIslemHatasi):
            self.gise.satin_al("K1", "A-1-1", odeme="kart")
        islem = kart._istemci._transactions["KP-000001"]
        self.assertTrue(islem["refunded"])
        self.assertEqual(len(self.gise.satislar()), 1)

    def test_gecersiz_odeme_kodu_hicbir_sey_yapmaz(self) -> None:
        with self.assertRaises(GecersizSecimHatasi):
            self.gise.satin_al("K1", "A-1-1", odeme="kripto")
        self.assertEqual(self.gise.koltuk_bul("K1", "A-1-1").durum_adi, "Boş")

    def test_odeme_yontemi_verilmeyen_gise_yalniz_nakit_kabul_eder(self) -> None:
        gise = BiletGisesi(ornek_gise(BUGUN).etkinlikler(), bugun=BUGUN)
        self.assertEqual([kod for kod, _ in gise.odeme_yontemleri()], ["nakit"])


class IptalVeRaporTestleri(unittest.TestCase):

    def setUp(self) -> None:
        self.gise = ornek_gise(BUGUN)
        self.gise.satin_al("K1", "B-1-3", "erken", ["vip", "sigorta"])  # 1045.00
        self.gise.satin_al("T1", "P-2-4", "ogrenci")                     # 262.50
        self.gise.satin_al("F1", "A-1-5", "kurumsal", ["otopark"])       # 245.00

    def test_toplam_ciro(self) -> None:
        self.assertEqual(self.gise.toplam_ciro(), Decimal("1552.50"))

    def test_iptal_koltugu_bosaltir_ve_ciroyu_dusurur(self) -> None:
        satis = self.gise.satis_iptal(1)
        self.assertTrue(satis.iptal_edildi)
        self.assertEqual(satis.koltuk.durum_adi, "Boş")
        self.assertEqual(self.gise.toplam_ciro(), Decimal("507.50"))
        self.assertEqual(len(self.gise.satislar()), 2)
        self.assertEqual(len(self.gise.satislar(iptaller_dahil=True)), 3)

    def test_ayni_satis_iki_kez_iptal_edilemez(self) -> None:
        self.gise.satis_iptal(2)
        with self.assertRaises(GecersizIslemHatasi):
            self.gise.satis_iptal(2)

    def test_iptal_edilen_koltuk_yeniden_satilabilir(self) -> None:
        self.gise.satis_iptal(1)
        self.assertEqual(self.gise.satin_al("K1", "B-1-3").no, 4)

    def test_etkinlik_ozeti(self) -> None:
        self.gise.satis_iptal(1)
        ozet = [(e.kod, adet, ciro) for e, adet, ciro in self.gise.etkinlik_ozeti()]
        self.assertEqual(ozet, [("K1", 0, Decimal("0.00")),
                                ("T1", 1, Decimal("262.50")),
                                ("F1", 1, Decimal("245.00"))])


class HataTestleri(unittest.TestCase):

    def setUp(self) -> None:
        self.gise = ornek_gise(BUGUN)

    def test_olmayan_etkinlik(self) -> None:
        with self.assertRaises(BulunamadiHatasi):
            self.gise.satin_al("X9", "A-1-1")

    def test_olmayan_koltuk(self) -> None:
        with self.assertRaises(BulunamadiHatasi):
            self.gise.satin_al("K1", "Z-1-1")

    def test_olmayan_satis(self) -> None:
        with self.assertRaises(BulunamadiHatasi):
            self.gise.satis_iptal(99)

    def test_gecersiz_tarife_koltugu_satmaz(self) -> None:
        with self.assertRaises(GecersizSecimHatasi):
            self.gise.satin_al("K1", "A-1-1", "bedava")
        self.assertEqual(self.gise.koltuk_bul("K1", "A-1-1").durum_adi, "Boş")

    def test_gecersiz_ekstra_koltugu_satmaz(self) -> None:
        with self.assertRaises(GecersizSecimHatasi):
            self.gise.satin_al("K1", "A-1-1", "standart", ["havai_fisek"])
        self.assertEqual(self.gise.koltuk_bul("K1", "A-1-1").durum_adi, "Boş")
        self.assertEqual(self.gise.satislar(), [])

    def test_gecmis_etkinlige_bilet_satilamaz(self) -> None:
        # Aynı etkinlikler, bütün etkinlik tarihlerinden sonraki bir günde
        gise = BiletGisesi(ornek_gise(BUGUN).etkinlikler(), bugun=date(2027, 6, 1))
        with self.assertRaises(GecersizIslemHatasi):
            gise.satin_al("K1", "A-1-1")
        self.assertEqual(gise.koltuk_bul("K1", "A-1-1").durum_adi, "Boş")

    def test_bos_koltuk_birakilamaz(self) -> None:
        with self.assertRaises(GecersizIslemHatasi):
            self.gise.koltuk_birak("K1", "A-1-1")


class YanYanaBosKoltukTestleri(unittest.TestCase):

    def setUp(self) -> None:
        self.gise = ornek_gise(BUGUN)

    def kodlar(self, adet: int, etkinlik: str = "K1"):
        return [k.kod for k in self.gise.yan_yana_bos_bul(etkinlik, adet)]

    def test_bos_salonda_on_siranin_basini_verir(self) -> None:
        self.assertEqual(self.kodlar(3), ["A-1-1", "A-1-2", "A-1-3"])

    def test_dolu_koltuk_grubu_boler(self) -> None:
        self.gise.satin_al("K1", "A-1-3")
        self.assertEqual(self.kodlar(3), ["A-1-4", "A-1-5", "A-1-6"])

    def test_tutulan_koltuk_da_dolu_sayilir(self) -> None:
        self.gise.koltuk_tut("K1", "A-1-2")
        self.assertEqual(self.kodlar(2), ["A-1-3", "A-1-4"])

    def test_grup_sira_sonunu_asmaz(self) -> None:
        sira_uzunlugu = len(self.gise.etkinlik_bul("K1").salon.cocuklar()[0].cocuklar()[0].koltuklar())
        with self.assertRaises(BulunamadiHatasi):
            self.gise.yan_yana_bos_bul("K1", sira_uzunlugu + 1)

    def test_on_sirada_yer_yoksa_arka_siraya_veya_baska_bloga_gecer(self) -> None:
        salon = self.gise.etkinlik_bul("K1").salon
        for koltuk in salon.olustur_iterator("sahne"):
            if koltuk.sira_no == 1 and koltuk.kod.startswith("A-"):
                koltuk.sat()
        sonuc = self.kodlar(2)
        self.assertNotEqual(sonuc[0][:4], "A-1-")
        self.assertEqual(sonuc[0].rsplit("-", 1)[0], sonuc[1].rsplit("-", 1)[0])

    def test_gecersiz_adet_hata_verir(self) -> None:
        with self.assertRaises(GecersizIslemHatasi):
            self.gise.yan_yana_bos_bul("K1", 0)


if __name__ == "__main__":
    unittest.main()
