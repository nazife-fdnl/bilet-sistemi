"""Iterator kalıbı testleri: salon ağacını farklı sıralarla gezmek."""

import unittest

from bilet_sistemi.hatalar import GecersizIslemHatasi
from bilet_sistemi.salon import (
    GEZINME_SIRALARI,
    BosKoltukIteratoru,
    KoltukIteratoru,
    SahneyeYakinIteratoru,
    SiraSiraIteratoru,
    salon_olustur,
)


def kodlar(iterator):
    return [koltuk.kod for koltuk in iterator]


class GezintiTestleri(unittest.TestCase):

    def setUp(self) -> None:
        # A: 2 sıra x 3 koltuk, B: 2 sıra x 2 koltuk
        self.salon = salon_olustur("Salon", {"A": (2, 3), "B": (2, 2)})

    def test_sira_sira_iterator_agac_sirasiyla_gezer(self) -> None:
        self.assertEqual(kodlar(self.salon.olustur_iterator("sira")),
                         ["A-1-1", "A-1-2", "A-1-3", "A-2-1", "A-2-2", "A-2-3",
                          "B-1-1", "B-1-2", "B-2-1", "B-2-2"])

    def test_for_dongusu_varsayilan_iteratoru_kullanir(self) -> None:
        self.assertEqual(kodlar(self.salon), kodlar(SiraSiraIteratoru(self.salon)))

    def test_sahneye_yakin_iterator_once_on_siralari_verir(self) -> None:
        self.assertEqual(kodlar(self.salon.olustur_iterator("sahne")),
                         ["A-1-1", "A-1-2", "A-1-3", "B-1-1", "B-1-2",
                          "A-2-1", "A-2-2", "A-2-3", "B-2-1", "B-2-2"])

    def test_bos_koltuk_iteratoru_dolu_koltuklari_atlar(self) -> None:
        self.salon.koltuk_bul("A-1-2").sat()
        self.salon.koltuk_bul("B-1-1").tut()
        bos = kodlar(self.salon.olustur_iterator("bos"))
        self.assertNotIn("A-1-2", bos)
        self.assertNotIn("B-1-1", bos)
        self.assertEqual(len(bos), self.salon.bos_koltuk_sayisi())

    def test_bos_koltuklar_sahneye_yakin_sirayla_gezilebilir(self) -> None:
        self.salon.koltuk_bul("A-1-1").sat()
        self.assertEqual(kodlar(self.salon.olustur_iterator("bos_sahne"))[:3],
                         ["A-1-2", "A-1-3", "B-1-1"])

    def test_iterator_tukenince_stopiteration_firlatir(self) -> None:
        iterator = self.salon.cocuklar()[1].cocuklar()[0].olustur_iterator()  # B-1 sırası
        self.assertEqual(next(iterator).kod, "B-1-1")
        self.assertEqual(next(iterator).kod, "B-1-2")
        with self.assertRaises(StopIteration):
            next(iterator)

    def test_basa_don_gezinmeyi_yeniden_baslatir(self) -> None:
        for iterator in (SiraSiraIteratoru(self.salon), SahneyeYakinIteratoru(self.salon),
                         BosKoltukIteratoru(SiraSiraIteratoru(self.salon))):
            with self.subTest(iterator=type(iterator).__name__):
                ilk = kodlar(iterator)
                iterator.basa_don()
                self.assertEqual(kodlar(iterator), ilk)

    def test_iki_iterator_birbirinden_bagimsiz_ilerler(self) -> None:
        birinci = self.salon.olustur_iterator()
        ikinci = self.salon.olustur_iterator()
        next(birinci)
        next(birinci)
        self.assertEqual(next(ikinci).kod, "A-1-1")
        self.assertEqual(next(birinci).kod, "A-1-3")

    def test_ic_ice_olmayan_grup_da_gezilebilir(self) -> None:
        # Iterator ağacın derinliğini bilmez: tek sıralık bir grup da aynı şekilde gezilir.
        sira = self.salon.cocuklar()[0].cocuklar()[1]  # A-2
        self.assertEqual(kodlar(sira.olustur_iterator("sahne")), ["A-2-1", "A-2-2", "A-2-3"])

    def test_her_gezinme_sirasi_bir_iterator_uretir(self) -> None:
        for sira in GEZINME_SIRALARI:
            with self.subTest(sira=sira):
                self.assertIsInstance(self.salon.olustur_iterator(sira), KoltukIteratoru)

    def test_bilinmeyen_gezinme_sirasi_hata_verir(self) -> None:
        with self.assertRaises(GecersizIslemHatasi):
            self.salon.olustur_iterator("rastgele")

    def test_koltuk_bul_iterator_ile_calisir(self) -> None:
        self.assertEqual(self.salon.koltuk_bul("B-2-2").kod, "B-2-2")
        self.assertIsNone(self.salon.koltuk_bul("Z-1-1"))


if __name__ == "__main__":
    unittest.main()
