"""Command kalıbı testleri: komutlar ve işlem yöneticisi (geri al / yinele)."""

import unittest
from datetime import date
from decimal import Decimal

from bilet_sistemi.hatalar import GecersizIslemHatasi, OdemeReddedildiHatasi
from bilet_sistemi.komut import (
    IslemYoneticisi,
    KoltukBirakKomutu,
    KoltukTutKomutu,
    SatinAlKomutu,
    SatisIptalKomutu,
)
from bilet_sistemi.uygulama import ornek_gise

BUGUN = date(2026, 11, 24)


class KomutTestleri(unittest.TestCase):
    """Her komut kendi işini ve tersini bilir."""

    def setUp(self) -> None:
        self.gise = ornek_gise(BUGUN)

    def durum(self, etkinlik: str, koltuk: str) -> str:
        return self.gise.koltuk_bul(etkinlik, koltuk).durum_adi

    def test_satin_al_ve_geri_al(self) -> None:
        komut = SatinAlKomutu(self.gise, "K1", "B-1-3", "erken", ["vip", "sigorta"], "kart")
        self.assertEqual(komut.aciklama, "Satın alma: K1 B-1-3")
        komut.calistir()
        self.assertEqual(komut.satis.tutar, Decimal("1045.00"))
        self.assertEqual(komut.aciklama,
                         "Satın alma: satış 1, Rock Gecesi B-1-3, 1045.00 TL (Kredi kartı)")
        komut.geri_al()
        self.assertTrue(komut.satis.iptal_edildi)
        self.assertTrue(komut.satis.odeme.iade_edildi)
        self.assertEqual(self.durum("K1", "B-1-3"), "Boş")

    def test_tutulmus_koltugun_satisi_geri_alininca_koltuk_yine_tutulu_olur(self) -> None:
        self.gise.koltuk_tut("F1", "A-1-5")
        komut = SatinAlKomutu(self.gise, "F1", "A-1-5")
        komut.calistir()
        komut.geri_al()
        self.assertEqual(self.durum("F1", "A-1-5"), "Tutuldu")

    def test_koltuk_tut_ve_geri_al(self) -> None:
        komut = KoltukTutKomutu(self.gise, "F1", "A-1-5")
        komut.calistir()
        self.assertEqual(self.durum("F1", "A-1-5"), "Tutuldu")
        komut.geri_al()
        self.assertEqual(self.durum("F1", "A-1-5"), "Boş")

    def test_koltuk_birak_ve_geri_al(self) -> None:
        self.gise.koltuk_tut("F1", "A-1-5")
        komut = KoltukBirakKomutu(self.gise, "F1", "A-1-5")
        komut.calistir()
        self.assertEqual(self.durum("F1", "A-1-5"), "Boş")
        komut.geri_al()
        self.assertEqual(self.durum("F1", "A-1-5"), "Tutuldu")

    def test_iptali_geri_almak_ayni_satisi_geri_getirir(self) -> None:
        satis = self.gise.satin_al("F1", "A-1-5", "kurumsal", ["otopark"], "cuzdan")
        cuzdan = self.gise.odeme_yontemi_bul("cuzdan")
        komut = SatisIptalKomutu(self.gise, satis.no)
        komut.calistir()
        self.assertEqual(cuzdan._api.bakiye, "3000.00")
        komut.geri_al()
        self.assertFalse(satis.iptal_edildi)
        self.assertEqual(satis.no, 1)
        self.assertEqual(self.durum("F1", "A-1-5"), "Satıldı")
        self.assertEqual(satis.odeme.referans, "CZ-00002")  # ödeme yeniden alındı
        self.assertEqual(cuzdan._api.bakiye, "2755.00")
        self.assertEqual(self.gise.toplam_ciro(), Decimal("245.00"))

    def test_iptali_geri_alma_koltuk_baskasina_satildiysa_ode_ve_iade(self) -> None:
        satis = self.gise.satin_al("K1", "A-1-1", odeme="kart")
        komut = SatisIptalKomutu(self.gise, satis.no)
        komut.calistir()
        self.gise.satin_al("K1", "A-1-1", odeme="nakit")  # koltuğu başkası aldı
        with self.assertRaises(GecersizIslemHatasi):
            komut.geri_al()
        self.assertTrue(satis.iptal_edildi)
        kart = self.gise.odeme_yontemi_bul("kart")
        self.assertTrue(kart._istemci._transactions["KP-000002"]["refunded"])

    def test_iptal_edilmemis_satis_geri_yuklenemez(self) -> None:
        satis = self.gise.satin_al("K1", "A-1-1")
        with self.assertRaises(GecersizIslemHatasi):
            self.gise.satis_geri_yukle(satis.no)


class IslemYoneticisiTestleri(unittest.TestCase):
    """Invoker: geçmiş, geri al, yinele."""

    def setUp(self) -> None:
        self.gise = ornek_gise(BUGUN)
        self.yonetici = IslemYoneticisi()

    def test_geri_al_en_son_islemi_geri_alir(self) -> None:
        tut = self.yonetici.calistir(KoltukTutKomutu(self.gise, "F1", "A-1-5"))
        sat = self.yonetici.calistir(SatinAlKomutu(self.gise, "F1", "A-1-5"))
        self.assertIs(self.yonetici.geri_al(), sat)
        self.assertEqual(self.gise.koltuk_bul("F1", "A-1-5").durum_adi, "Tutuldu")
        self.assertIs(self.yonetici.geri_al(), tut)
        self.assertEqual(self.gise.koltuk_bul("F1", "A-1-5").durum_adi, "Boş")
        self.assertEqual(self.yonetici.gecmis(), [])
        self.assertEqual(self.yonetici.yinelenebilirler(), [sat, tut])

    def test_yinele_geri_alinani_yeniden_calistirir(self) -> None:
        self.yonetici.calistir(KoltukTutKomutu(self.gise, "F1", "A-1-5"))
        self.yonetici.geri_al()
        self.yonetici.yinele()
        self.assertEqual(self.gise.koltuk_bul("F1", "A-1-5").durum_adi, "Tutuldu")
        self.assertEqual(len(self.yonetici.gecmis()), 1)

    def test_satin_almanin_yinelenmesi_ayni_satisi_geri_getirir(self) -> None:
        komut = self.yonetici.calistir(SatinAlKomutu(self.gise, "K1", "A-1-1", odeme="kart"))
        self.yonetici.geri_al()
        self.assertTrue(komut.satis.iptal_edildi)
        self.yonetici.yinele()
        self.assertEqual(komut.satis.no, 1)
        self.assertFalse(komut.satis.iptal_edildi)
        self.assertEqual(komut.satis.odeme.referans, "KP-000002")  # ödeme yeniden alındı
        self.assertEqual(len(self.gise.satislar(iptaller_dahil=True)), 1)

    def test_satin_al_iptal_zinciri_geri_alinip_yinelenebilir(self) -> None:
        satin_al = self.yonetici.calistir(SatinAlKomutu(self.gise, "K1", "A-1-1"))
        self.yonetici.calistir(SatisIptalKomutu(self.gise, satin_al.satis.no))
        self.yonetici.geri_al()   # iptal geri alındı: satış geçerli
        self.yonetici.geri_al()   # satın alma geri alındı: satış iptal
        self.yonetici.yinele()    # satın alma yinelendi: aynı satış geçerli
        self.yonetici.yinele()    # iptal yinelendi
        self.assertEqual(self.yonetici.yinelenebilirler(), [])
        self.assertTrue(satin_al.satis.iptal_edildi)
        self.assertEqual(self.gise.koltuk_bul("K1", "A-1-1").durum_adi, "Boş")
        self.assertEqual(len(self.gise.satislar(iptaller_dahil=True)), 1)

    def test_yeni_islem_yinelenebilirleri_siler(self) -> None:
        self.yonetici.calistir(KoltukTutKomutu(self.gise, "F1", "A-1-5"))
        self.yonetici.geri_al()
        self.yonetici.calistir(KoltukTutKomutu(self.gise, "F1", "A-1-6"))
        self.assertEqual(self.yonetici.yinelenebilirler(), [])
        with self.assertRaises(GecersizIslemHatasi):
            self.yonetici.yinele()

    def test_basarisiz_komut_gecmise_yazilmaz(self) -> None:
        with self.assertRaises(GecersizIslemHatasi):
            self.yonetici.calistir(KoltukBirakKomutu(self.gise, "F1", "A-1-5"))
        self.assertEqual(self.yonetici.gecmis(), [])

    def test_geri_alma_basarisiz_olursa_komut_gecmiste_kalir(self) -> None:
        satis = self.gise.satin_al("K1", "B-1-1", "standart", ["vip"], "cuzdan")  # 1150
        self.gise.satin_al("K1", "B-1-2", "standart", ["vip"], "cuzdan")          # 1150, bakiye 700
        iptal = self.yonetici.calistir(SatisIptalKomutu(self.gise, satis.no))     # bakiye 1850
        self.gise.satin_al("K1", "B-1-3", "standart", ["vip"], "cuzdan")          # bakiye 700
        with self.assertRaises(OdemeReddedildiHatasi):
            self.yonetici.geri_al()  # iptali geri almak 1150 TL ister, bakiye yetmez
        self.assertEqual(self.yonetici.gecmis(), [iptal])
        self.assertTrue(satis.iptal_edildi)
        self.assertEqual(self.gise.koltuk_bul("K1", "B-1-1").durum_adi, "Boş")

    def test_bos_yonetici(self) -> None:
        with self.assertRaises(GecersizIslemHatasi):
            self.yonetici.geri_al()
        with self.assertRaises(GecersizIslemHatasi):
            self.yonetici.yinele()


if __name__ == "__main__":
    unittest.main()
