"""Hazır senaryolarla çalışan demolar (kalıp değildir)."""

from __future__ import annotations

import tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Optional

from bilet_sistemi.arayuz.cli import KomutSatiriArayuzu, Cikti, senaryo_girdisi
from bilet_sistemi.ekstra import IptalSigortasi, Otopark, VipGiris
from bilet_sistemi.etkinlik import KonserOlusturucu, TiyatroOlusturucu
from bilet_sistemi.fiyat import ErkenKayitIndirimi, KurumsalIndirim, OgrenciIndirimi
from bilet_sistemi.hatalar import GecersizIslemHatasi
from bilet_sistemi.komut import IslemYoneticisi, KoltukTutKomutu, SatinAlKomutu
from bilet_sistemi.odeme import DijitalCuzdanAdaptoru, DijitalCuzdanApi, KartPosAdaptoru, KartPosClient
from bilet_sistemi.rapor import CsvRaporu, MarkdownRaporu
from bilet_sistemi.salon import salon_olustur
from bilet_sistemi.uygulama import ornek_gise

# Menü arayüzünü baştan sona dolaşan kullanıcı senaryosu.
KULLANICI_SENARYOSU = [
    "1",                                     # etkinlikleri listele
    "2", "K1",                               # konser salonunun haritası
    "3", "K1", "B-1-3", "3", "1,3", "2", "E",  # VIP blok, erken kayıt, VIP giriş + sigorta, kredi kartı
    "3", "T1", "P-2-4", "2", "", "1", "E",     # tiyatro ön sıra, öğrenci, nakit
    "4", "F1", "A-1-5",                      # konferans koltuğu tut
    "3", "F1", "A-1-5", "4", "2", "3", "E",    # tutulan koltuğu kurumsal + otopark ile sat, dijital cüzdan
    "4", "K1", "B-1-3",                      # satılmış koltuğu tutmaya çalış → hata
    "6", "1",                                # 1 numaralı satışı iptal et (kart ödemesi iade edilir)
    "7",                                     # satış raporu
    "8",                                     # son işlemi (iptali) geri al: satış 1 yeniden geçerli
    "10",                                    # işlem geçmişi
    "9",                                     # yinele: satış 1 yeniden iptal edilir
    "11", "K1", "3", "E",                    # 3 kişilik yan yana boş koltuk bul ve tut
    "13", "K1", "4",                         # boş koltukları sahneye en yakından listele (Iterator)
    "12", "3", "",                           # raporu Markdown olarak dosyaya aktar
    "2", "K1",                               # son durumda harita (iptal edilen ve tutulan koltuklar)
    "0",
]


def kullanici_demosu(cikti: Cikti = print, bugun: Optional[date] = None) -> None:
    """Menü arayüzünü hazır cevaplarla çalıştırır.

    Dışa aktarılan rapor, kullanıcının klasörünü kirletmemek için geçici
    bir klasöre yazılır ve demo bitince silinir.
    """
    gise = ornek_gise(bugun)
    with tempfile.TemporaryDirectory() as klasor:
        arayuz = KomutSatiriArayuzu(gise, senaryo_girdisi(KULLANICI_SENARYOSU, cikti), cikti,
                                    rapor_klasoru=Path(klasor))
        arayuz.calistir()


def kalip_turu(cikti: Cikti = print) -> None:
    """Dokuz kalıbı tek tek, doğrudan sınıflarıyla gösterir."""

    def baslik(metin: str) -> None:
        cikti("")
        cikti(f"=== {metin} ===")

    cikti("Etkinlik Bilet Satış ve Rezervasyon Sistemi - Kalıp Turu")

    baslik("1. Salon (Composite)")
    salon = salon_olustur("Kültür Merkezi", {"A": (5, 8), "B": (2, 6)}, vip_bloklar=["B"])
    cikti(str(salon))
    for blok in salon.cocuklar():
        cikti(f"  {blok}")

    baslik("2. Konser biletleri (Factory Method + Strategy)")
    konser = KonserOlusturucu("Rock Gecesi", Decimal("500"))
    b1 = konser.bilet_sat(salon.koltuk_bul("A-3-4"))
    b2 = konser.bilet_sat(salon.koltuk_bul("A-3-5"), OgrenciIndirimi())
    b3 = konser.bilet_sat(salon.koltuk_bul("B-1-1"), ErkenKayitIndirimi(etkinlige_kalan_gun=45))
    for bilet in (b1, b2, b3):
        cikti(f"  {bilet.aciklama()}  [{bilet.fiyat_stratejisi.ad}]  {bilet.fiyat()} TL")

    baslik("3. Tiyatro bileti (aynı salon, farklı ürün)")
    tiyatro = TiyatroOlusturucu("Hamlet", Decimal("300"))
    b4 = tiyatro.bilet_sat(salon.koltuk_bul("A-1-1"), KurumsalIndirim())
    cikti(f"  {b4.aciklama()}  [{b4.fiyat_stratejisi.ad}]  {b4.fiyat()} TL")

    baslik("4. Ekstra hizmetler (Decorator)")
    paket = IptalSigortasi(Otopark(VipGiris(b1)))
    cikti(f"  {paket.aciklama()}")
    cikti(f"  Toplam: {paket.fiyat()} TL")

    baslik("5. Koltuk durumları (State)")
    koltuk = salon.koltuk_bul("A-5-8")
    cikti(f"  {koltuk}")
    koltuk.tut()
    cikti(f"  tut()    -> {koltuk}")
    koltuk.birak()
    cikti(f"  birak()  -> {koltuk}")
    try:
        konser.bilet_sat(salon.koltuk_bul("A-3-4"))
    except GecersizIslemHatasi as hata:
        cikti(f"  Satılmış koltuğa tekrar satış denendi: {hata}")
    salon.koltuk_bul("A-3-4").iptal_et()
    cikti(f"  iptal_et() -> {salon.koltuk_bul('A-3-4')}")

    baslik("6. Salonun son durumu (Composite)")
    cikti(str(salon))
    for blok in salon.cocuklar():
        cikti(f"  {blok}")

    baslik("7. Ödeme sağlayıcıları (Adapter)")
    istemci = KartPosClient("BILETSIS-001")
    cikti(f"  Harici kütüphane: charge(amount_minor=50000, currency='TRY') -> "
          f"{istemci.charge(50000, 'TRY', 'deneme')}")
    yontemler = [KartPosAdaptoru(KartPosClient("BILETSIS-001")),
                 DijitalCuzdanAdaptoru(DijitalCuzdanApi("BILETSIS"))]
    for yontem in yontemler:
        kayit = yontem.odeme_al(Decimal("500.00"), "Rock Gecesi")
        yontem.iade_et(kayit)
        cikti(f"  {yontem.ad:<15} odeme_al(500.00) -> {kayit.referans}, "
              f"iade_et -> iade edildi: {kayit.iade_edildi}")

    baslik("8. Geri al / yinele (Command)")
    gise = ornek_gise()
    yonetici = IslemYoneticisi()
    yonetici.calistir(KoltukTutKomutu(gise, "F1", "A-1-5"))
    satin_al = yonetici.calistir(SatinAlKomutu(gise, "F1", "A-1-5", odeme="kart"))
    cikti(f"  {satin_al.aciklama}")
    cikti(f"  geri_al() -> {yonetici.geri_al().aciklama} geri alındı; koltuk: "
          f"{gise.koltuk_bul('F1', 'A-1-5').durum_adi}, ödeme iade: {satin_al.satis.odeme.iade_edildi}")
    cikti(f"  yinele()  -> {yonetici.yinele().aciklama}")
    cikti("  Geçmiş:")
    for komut in yonetici.gecmis():
        cikti(f"    - {komut.aciklama}")

    baslik("9. Salonu farklı sıralarla gezmek (Iterator)")
    for sira in ("sira", "sahne", "bos_sahne"):
        iterator = salon.olustur_iterator(sira)
        ilk_on = [next(iterator).kod for _ in range(10)]
        cikti(f"  olustur_iterator('{sira}'): {', '.join(ilk_on)} ...")
    cikti(f"  koltuk_bul('B-2-6') iterator ile -> {salon.koltuk_bul('B-2-6')}")
    gise.satin_al("F1", "A-1-2")
    cikti(f"  yan_yana_bos_bul('F1', 3) -> {', '.join(k.kod for k in gise.yan_yana_bos_bul('F1', 3))}")

    baslik("10. Satış raporunu dışa aktarmak (Template Method)")
    cikti("  Aynı şablon (başlık -> satırlar -> özet -> toplam), iki farklı biçim:")
    for rapor in (CsvRaporu(), MarkdownRaporu()):
        cikti(f"  --- {type(rapor).__name__} (.{rapor.uzanti}) ---")
        for satir in rapor.olustur(gise).splitlines():
            cikti(f"    {satir}".rstrip())
