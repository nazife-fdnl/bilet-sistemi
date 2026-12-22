"""Template Method kalıbı testleri: satış raporunun farklı biçimleri."""

import csv
import io
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from bilet_sistemi.rapor import RAPOR_BICIMLERI, CsvRaporu, MarkdownRaporu, MetinRaporu, SatisRaporu
from bilet_sistemi.uygulama import ornek_gise

BUGUN = date(2026, 11, 24)


class RaporTestleri(unittest.TestCase):

    def setUp(self) -> None:
        self.gise = ornek_gise(BUGUN)
        self.gise.satin_al("K1", "A-1-1")                                   # 1: iptal edilecek
        self.gise.satin_al("K1", "A-1-2", tarife="ogrenci", ekstralar=["otopark"])  # 2
        self.gise.satin_al("F1", "A-1-5", odeme="kart")                      # 3
        self.gise.satis_iptal(1)

    def test_metin_raporu_satislari_ozeti_ve_toplami_icerir(self) -> None:
        metin = MetinRaporu().olustur(self.gise)
        self.assertTrue(metin.startswith("No  Etkinlik"))
        self.assertIn("İPTAL", metin)
        self.assertIn("Etkinlik bazında:", metin)
        self.assertTrue(metin.rstrip().endswith(f"Toplam ciro: {self.gise.toplam_ciro()} TL"))

    def test_csv_raporu_gecerli_csv_dir_ve_iptalleri_icerir(self) -> None:
        satirlar = list(csv.reader(io.StringIO(CsvRaporu().olustur(self.gise))))
        self.assertEqual(satirlar[0][0], "no")
        self.assertEqual([s[0] for s in satirlar[1:4]], ["1", "2", "3"])
        self.assertEqual(satirlar[1][-1], "iptal")
        self.assertEqual(satirlar[2][5], "otopark")
        self.assertEqual(satirlar[-1][0], "TOPLAM")
        self.assertEqual(Decimal(satirlar[-1][6]), self.gise.toplam_ciro())

    def test_csv_virgullu_alani_tirnak_icine_alir(self) -> None:
        self.gise.etkinlik_bul("K1").ad = "Rock, Pop Gecesi"
        satirlar = list(csv.reader(io.StringIO(CsvRaporu().olustur(self.gise))))
        self.assertEqual(satirlar[2][2], "Rock, Pop Gecesi")
        self.assertEqual(len(satirlar[2]), 9)

    def test_markdown_raporu_kanca_ile_iptalleri_gizler(self) -> None:
        md = MarkdownRaporu().olustur(self.gise)
        self.assertIn("| 2 | Rock Gecesi | A-1-2 |", md)
        self.assertNotIn("| 1 |", md)
        self.assertIn(f"**Toplam:** 2 bilet, {self.gise.toplam_ciro()} TL", md)

    def test_toplam_her_bicimde_ayni_hesaplanir(self) -> None:
        ciro = str(self.gise.toplam_ciro())
        for anahtar, (_, sinif) in RAPOR_BICIMLERI.items():
            with self.subTest(bicim=anahtar):
                self.assertIn(ciro, sinif().olustur(self.gise).strip().splitlines()[-1])

    def test_satis_yokken_bos_rapor_kancasi(self) -> None:
        bos_gise = ornek_gise(BUGUN)
        self.assertIn("Henüz satış yok.", MetinRaporu().olustur(bos_gise))
        self.assertNotIn("Henüz", CsvRaporu().olustur(bos_gise))
        self.assertEqual(CsvRaporu().olustur(bos_gise).splitlines()[1].split(",")[0], "TOPLAM")

    def test_sablon_metot_adim_sirasini_belirler(self) -> None:
        cagrilar = []

        class IzleyenRapor(SatisRaporu):
            uzanti = "log"

            def baslik(self):
                cagrilar.append("baslik")
                return []

            def satis_satiri(self, satis):
                cagrilar.append("satir")
                return ""

            def ozet_satirlari(self, gise):
                cagrilar.append("ozet")
                return []

            def toplam_satirlari(self, bilet_sayisi, ciro):
                cagrilar.append("toplam")
                return []

        IzleyenRapor().olustur(self.gise)
        self.assertEqual(cagrilar, ["baslik", "satir", "satir", "satir", "ozet", "toplam"])

    def test_uzantilar(self) -> None:
        self.assertEqual({k: s().uzanti for k, (_, s) in RAPOR_BICIMLERI.items()},
                         {"metin": "txt", "csv": "csv", "markdown": "md"})

    def test_dosyaya_yaz_kodlamayi_kanca_ile_secer(self) -> None:
        with tempfile.TemporaryDirectory() as klasor:
            csv_yolu = CsvRaporu().dosyaya_yaz(self.gise, Path(klasor) / "r.csv")
            md_yolu = MarkdownRaporu().dosyaya_yaz(self.gise, Path(klasor) / "r.md")
            self.assertTrue(csv_yolu.read_bytes().startswith(b"\xef\xbb\xbf"))
            self.assertFalse(md_yolu.read_bytes().startswith(b"\xef\xbb\xbf"))
            self.assertEqual(md_yolu.read_text(encoding="utf-8"), MarkdownRaporu().olustur(self.gise))


if __name__ == "__main__":
    unittest.main()
