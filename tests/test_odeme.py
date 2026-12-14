"""Adapter kalıbı testleri: ödeme sağlayıcısı adaptörleri."""

import unittest
from decimal import Decimal

from bilet_sistemi.hatalar import GecersizIslemHatasi, OdemeReddedildiHatasi
from bilet_sistemi.odeme import (
    DijitalCuzdanAdaptoru,
    DijitalCuzdanApi,
    KartPosAdaptoru,
    KartPosClient,
    NakitOdeme,
    OdemeYontemi,
)


class KartPosAdaptoruTestleri(unittest.TestCase):

    def setUp(self) -> None:
        self.istemci = KartPosClient("BILETSIS-001", limit_minor=200_000)  # 2.000 TL limit
        self.kart = KartPosAdaptoru(self.istemci)

    def test_tl_tutari_kurus_olarak_gonderilir(self) -> None:
        kayit = self.kart.odeme_al(Decimal("1045.00"), "Satış 1")
        self.assertEqual(kayit.referans, "KP-000001")
        self.assertEqual(kayit.tutar, Decimal("1045.00"))
        self.assertEqual(kayit.yontem, "Kredi kartı")
        self.assertEqual(self.istemci._transactions["KP-000001"]["amount_minor"], 104500)

    def test_kurus_hassasiyeti_korunur(self) -> None:
        kayit = self.kart.odeme_al(Decimal("262.50"), "Satış 2")
        self.assertEqual(self.istemci._transactions[kayit.referans]["amount_minor"], 26250)

    def test_limit_asiminda_odeme_reddedilir(self) -> None:
        with self.assertRaises(OdemeReddedildiHatasi) as baglam:
            self.kart.odeme_al(Decimal("2500.00"), "Büyük tutar")
        self.assertEqual(str(baglam.exception), "Ödeme reddedildi (Kredi kartı): kart işlem limiti aşıldı.")

    def test_iade(self) -> None:
        kayit = self.kart.odeme_al(Decimal("500.00"), "Satış")
        self.kart.iade_et(kayit)
        self.assertTrue(kayit.iade_edildi)
        self.assertTrue(self.istemci._transactions[kayit.referans]["refunded"])

    def test_ayni_odeme_iki_kez_iade_edilemez(self) -> None:
        kayit = self.kart.odeme_al(Decimal("500.00"), "Satış")
        self.kart.iade_et(kayit)
        with self.assertRaises(GecersizIslemHatasi):
            self.kart.iade_et(kayit)


class DijitalCuzdanAdaptoruTestleri(unittest.TestCase):

    def setUp(self) -> None:
        self.api = DijitalCuzdanApi("BILETSIS", musteri_bakiyesi="1000.00")
        self.cuzdan = DijitalCuzdanAdaptoru(self.api)

    def test_iki_adimli_akis_tek_cagrida_tamamlanir(self) -> None:
        kayit = self.cuzdan.odeme_al(Decimal("262.50"), "Satış 1")
        self.assertEqual(kayit.referans, "CZ-00001")
        self.assertEqual(self.api._islemler["CZ-00001"]["durum"], "TAMAMLANDI")
        self.assertEqual(self.api.bakiye, "737.50")

    def test_yetersiz_bakiye_sistem_hatasina_cevrilir(self) -> None:
        with self.assertRaises(OdemeReddedildiHatasi) as baglam:
            self.cuzdan.odeme_al(Decimal("1045.00"), "Satış")
        self.assertEqual(str(baglam.exception), "Ödeme reddedildi (Dijital cüzdan): cüzdan bakiyesi yetersiz.")
        self.assertEqual(self.api.bakiye, "1000.00")

    def test_iade_bakiyeyi_geri_yukler(self) -> None:
        kayit = self.cuzdan.odeme_al(Decimal("245.00"), "Satış")
        self.cuzdan.iade_et(kayit)
        self.assertTrue(kayit.iade_edildi)
        self.assertEqual(self.api.bakiye, "1000.00")

    def test_ayni_odeme_iki_kez_iade_edilemez(self) -> None:
        kayit = self.cuzdan.odeme_al(Decimal("245.00"), "Satış")
        self.cuzdan.iade_et(kayit)
        with self.assertRaises(GecersizIslemHatasi):
            self.cuzdan.iade_et(kayit)


class OdemeArayuzuTestleri(unittest.TestCase):

    def test_nakit_odeme(self) -> None:
        nakit = NakitOdeme()
        kayit = nakit.odeme_al(Decimal("350.00"), "Satış")
        self.assertEqual((kayit.yontem, kayit.referans), ("Nakit", "NAKIT-0001"))
        nakit.iade_et(kayit)
        self.assertTrue(kayit.iade_edildi)

    def test_istemci_butun_yontemleri_ayni_arayuzle_kullanir(self) -> None:
        yontemler = [
            NakitOdeme(),
            KartPosAdaptoru(KartPosClient("BILETSIS-001")),
            DijitalCuzdanAdaptoru(DijitalCuzdanApi("BILETSIS")),
        ]
        for yontem in yontemler:
            with self.subTest(yontem=yontem.ad):
                self.assertIsInstance(yontem, OdemeYontemi)
                kayit = yontem.odeme_al(Decimal("100.00"), "Ortak arayüz")
                yontem.iade_et(kayit)
                self.assertTrue(kayit.iade_edildi)

    def test_uyarlanan_kutuphaneler_hedef_arayuzu_uygulamaz(self) -> None:
        # Adapter'ın varlık sebebi: harici sınıflar bizim arayüzümüze uymaz.
        self.assertFalse(issubclass(KartPosClient, OdemeYontemi))
        self.assertFalse(issubclass(DijitalCuzdanApi, OdemeYontemi))
        self.assertFalse(hasattr(KartPosClient, "odeme_al"))
        self.assertFalse(hasattr(DijitalCuzdanApi, "odeme_al"))


if __name__ == "__main__":
    unittest.main()
