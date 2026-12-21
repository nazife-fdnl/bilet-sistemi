"""Bilet gişesi: kalıpları bir araya getirip satış işlemlerini yürüten servis."""

from __future__ import annotations

from collections import OrderedDict
from datetime import date
from decimal import Decimal
from typing import Callable, Dict, List, Optional, Sequence, Tuple, Type

from bilet_sistemi.ekstra import EkstraHizmet, IptalSigortasi, Otopark, VipGiris
from bilet_sistemi.etkinlik import Bilet
from bilet_sistemi.fiyat import (
    ErkenKayitIndirimi,
    FiyatStratejisi,
    KurumsalIndirim,
    OgrenciIndirimi,
    StandartFiyat,
)
from bilet_sistemi.hatalar import (
    BiletSistemiHatasi,
    BulunamadiHatasi,
    GecersizIslemHatasi,
    GecersizSecimHatasi,
)
from bilet_sistemi.odeme import NakitOdeme, OdemeYontemi
from bilet_sistemi.para import yuvarla
from bilet_sistemi.salon import Koltuk
from bilet_sistemi.uygulama.etkinlik import Etkinlik
from bilet_sistemi.uygulama.satis import Satis

# Tarife kodu → (gösterilecek ad, strateji nesnesini üreten fonksiyon).
# Lambdalar yalnızca menüdeki kodu bir FiyatStratejisi nesnesine çevirir;
# Strategy rolünü üstlenmez (roller fiyat/strateji.py'deki sınıflardadır).
# Erken kayıt indirimi etkinliğe kalan güne göre çalıştığı için
# fonksiyonlar etkinliği ve bugünün tarihini alır.
TarifeUretici = Callable[[Etkinlik, date], FiyatStratejisi]
TARIFELER: "OrderedDict[str, Tuple[str, TarifeUretici]]" = OrderedDict([
    ("standart", ("Standart", lambda e, bugun: StandartFiyat())),
    ("ogrenci", ("Öğrenci (%30 indirim)", lambda e, bugun: OgrenciIndirimi())),
    ("erken", ("Erken kayıt (30+ gün kala %20 indirim)",
               lambda e, bugun: ErkenKayitIndirimi(e.kalan_gun(bugun)))),
    ("kurumsal", ("Kurumsal (%15 indirim)", lambda e, bugun: KurumsalIndirim())),
])

# Ekstra kodu → (gösterilecek ad, dekoratör sınıfı).
EKSTRALAR: "OrderedDict[str, Tuple[str, Type[EkstraHizmet]]]" = OrderedDict([
    ("vip", ("VIP giriş (+150 TL)", VipGiris)),
    ("otopark", ("Otopark (+75 TL)", Otopark)),
    ("sigorta", ("İptal sigortası (+%10)", IptalSigortasi)),
])


# [Adapter kalıbı] Rol: Client
# Gişe ödemeleri yalnızca OdemeYontemi arayüzü üzerinden alır ve iade eder;
# hangi sağlayıcı kütüphanesinin arkada çalıştığını bilmez.
#
# [Command kalıbı] Rol: Receiver
# Komutlar (komut/komutlar.py) işi bu sınıfın metotlarına yaptırır; geri alma
# için gereken ters işlemler de (satis_iptal, satis_geri_yukle, koltuk_birak) buradadır.
class BiletGisesi:
    """Etkinlikleri ve satışları yöneten uygulama servisi.

    Kullanıcı arayüzü yalnızca bu sınıfla konuşur. İçeride kalıplar şöyle kullanılır:
      - koltuk bulma ve doluluk:      Composite (Etkinlik.salon)
      - bilet üretimi:                Factory Method (Etkinlik.olusturucu)
      - tarife:                       Strategy (TARIFELER)
      - ekstralar:                    Decorator (EKSTRALAR)
      - tut / sat / bırak / iptal:    State (Koltuk)
      - ödeme ve iade:                Adapter (OdemeYontemi; bu sınıf Client'tır)
      - geri al / yinele:             Command (komutlar bu sınıfı Receiver olarak kullanır)
    """

    def __init__(self, etkinlikler: Sequence[Etkinlik], bugun: Optional[date] = None,
                 odeme_yontemleri: Optional[Dict[str, OdemeYontemi]] = None) -> None:
        self._etkinlikler: Dict[str, Etkinlik] = OrderedDict((e.kod, e) for e in etkinlikler)
        self._bugun = bugun
        # Kod → ödeme yöntemi; verilmezse yalnızca nakit kabul edilir.
        self._odeme_yontemleri: Dict[str, OdemeYontemi] = OrderedDict(
            odeme_yontemleri or {"nakit": NakitOdeme()})
        self._satislar: List[Satis] = []
        self._sonraki_no = 1

    # --- Sorgular ---

    @property
    def bugun(self) -> date:
        return self._bugun or date.today()

    def etkinlikler(self) -> List[Etkinlik]:
        return list(self._etkinlikler.values())

    def etkinlik_bul(self, kod: str) -> Etkinlik:
        etkinlik = self._etkinlikler.get(kod.strip().upper())
        if etkinlik is None:
            raise BulunamadiHatasi(f"'{kod}' kodlu etkinlik yok.")
        return etkinlik

    def koltuk_bul(self, etkinlik_kodu: str, koltuk_kodu: str) -> Koltuk:
        etkinlik = self.etkinlik_bul(etkinlik_kodu)
        koltuk = etkinlik.salon.koltuk_bul(koltuk_kodu.strip().upper())
        if koltuk is None:
            raise BulunamadiHatasi(f"{etkinlik.ad} salonunda '{koltuk_kodu}' kodlu koltuk yok.")
        return koltuk

    def yan_yana_bos_bul(self, etkinlik_kodu: str, adet: int) -> List[Koltuk]:
        """Aynı sırada yan yana 'adet' kadar boş koltuk bulur; sahneye en yakın olanı döner.

        Salon, boş koltukları sahneye en yakından başlayarak veren iterator ile
        gezilir; aynı sırada numarası ardışık gelen koltuklar bir grup sayılır.
        """
        etkinlik = self.etkinlik_bul(etkinlik_kodu)
        if adet < 1:
            raise GecersizIslemHatasi("Koltuk sayısı en az 1 olmalı.")
        grup: List[Koltuk] = []
        for koltuk in etkinlik.salon.olustur_iterator("bos_sahne"):
            if grup and not self._yan_yana_mi(grup[-1], koltuk):
                grup = []
            grup.append(koltuk)
            if len(grup) == adet:
                return grup
        raise BulunamadiHatasi(f"{etkinlik.ad}: yan yana {adet} boş koltuk yok.")

    @staticmethod
    def _yan_yana_mi(onceki: Koltuk, koltuk: Koltuk) -> bool:
        """Koltuk kodları 'Blok-Sıra-Numara' biçimindedir; aynı sıra ve ardışık numara mı?"""
        onceki_sira, onceki_no = onceki.kod.rsplit("-", 1)
        sira, numara = koltuk.kod.rsplit("-", 1)
        return sira == onceki_sira and int(numara) == int(onceki_no) + 1

    def satislar(self, iptaller_dahil: bool = False) -> List[Satis]:
        if iptaller_dahil:
            return list(self._satislar)
        return [s for s in self._satislar if not s.iptal_edildi]

    def odeme_yontemleri(self) -> List[Tuple[str, OdemeYontemi]]:
        """(kod, ödeme yöntemi) çiftleri, tanımlandıkları sırayla."""
        return list(self._odeme_yontemleri.items())

    def odeme_yontemi_bul(self, kod: str) -> OdemeYontemi:
        if kod not in self._odeme_yontemleri:
            raise GecersizSecimHatasi(f"'{kod}' diye bir ödeme yöntemi yok.")
        return self._odeme_yontemleri[kod]

    def satis_bul(self, no: int) -> Satis:
        for satis in self._satislar:
            if satis.no == no:
                return satis
        raise BulunamadiHatasi(f"{no} numaralı satış yok.")

    # --- Fiyat ---

    def strateji_olustur(self, etkinlik: Etkinlik, tarife: str) -> FiyatStratejisi:
        if tarife not in TARIFELER:
            raise GecersizSecimHatasi(f"'{tarife}' diye bir tarife yok.")
        _, uretici = TARIFELER[tarife]
        return uretici(etkinlik, self.bugun)

    @staticmethod
    def ekstralari_dogrula(ekstralar: Sequence[str]) -> None:
        for kod in ekstralar:
            if kod not in EKSTRALAR:
                raise GecersizSecimHatasi(f"'{kod}' diye bir ekstra hizmet yok.")

    @classmethod
    def ekstralari_ekle(cls, bilet: Bilet, ekstralar: Sequence[str]) -> Bilet:
        """Seçilen ekstraları verilen sırayla biletin etrafına sarar (Decorator)."""
        cls.ekstralari_dogrula(ekstralar)
        for kod in ekstralar:
            _, dekorator = EKSTRALAR[kod]
            bilet = dekorator(bilet)
        return bilet

    def fiyat_teklifi(self, etkinlik_kodu: str, koltuk_kodu: str,
                      tarife: str = "standart", ekstralar: Sequence[str] = ()) -> Bilet:
        """Satış yapmadan, koltuğun durumunu değiştirmeden fiyat hesaplar."""
        etkinlik = self.etkinlik_bul(etkinlik_kodu)
        koltuk = self.koltuk_bul(etkinlik.kod, koltuk_kodu)
        bilet = etkinlik.olusturucu.bilet_olustur(koltuk, self.strateji_olustur(etkinlik, tarife))
        return self.ekstralari_ekle(bilet, ekstralar)

    # --- İşlemler ---

    def satin_al(self, etkinlik_kodu: str, koltuk_kodu: str,
                 tarife: str = "standart", ekstralar: Sequence[str] = (),
                 odeme: str = "nakit") -> Satis:
        """Ödemeyi alır ve bileti satar. Koltuk boş veya tutulmuş olmalıdır.

        Ödeme reddedilirse koltuk satılmaz. Ödeme alındıktan sonra koltuk
        satılamazsa (ör. zaten satılmış) ödeme aynı yöntemle iade edilir.
        """
        etkinlik = self.etkinlik_bul(etkinlik_kodu)
        koltuk = self.koltuk_bul(etkinlik.kod, koltuk_kodu)
        if etkinlik.kalan_gun(self.bugun) < 0:
            raise GecersizIslemHatasi(f"{etkinlik.ad} etkinliği geçmişte kaldı; bilet satılamaz.")
        strateji = self.strateji_olustur(etkinlik, tarife)
        # Ekstra ve ödeme kodları ödemeden önce denetlenir; geçersizse hiçbir şey olmaz.
        self.ekstralari_dogrula(ekstralar)
        yontem = self.odeme_yontemi_bul(odeme)

        tutar = self.fiyat_teklifi(etkinlik.kod, koltuk.kod, tarife, ekstralar).fiyat()
        odeme_kaydi = yontem.odeme_al(tutar, f"{etkinlik.ad} / {koltuk.kod}")
        try:
            bilet = etkinlik.olusturucu.bilet_sat(koltuk, strateji)
        except BiletSistemiHatasi:
            yontem.iade_et(odeme_kaydi)
            raise
        bilet = self.ekstralari_ekle(bilet, ekstralar)
        satis = Satis(self._sonraki_no, etkinlik, koltuk, bilet, bilet.fiyat(), strateji.ad,
                      list(ekstralar), odeme=odeme_kaydi, odeme_kodu=odeme)
        self._sonraki_no += 1
        self._satislar.append(satis)
        return satis

    def koltuk_tut(self, etkinlik_kodu: str, koltuk_kodu: str) -> Koltuk:
        koltuk = self.koltuk_bul(etkinlik_kodu, koltuk_kodu)
        koltuk.tut()
        return koltuk

    def koltuk_birak(self, etkinlik_kodu: str, koltuk_kodu: str) -> Koltuk:
        koltuk = self.koltuk_bul(etkinlik_kodu, koltuk_kodu)
        koltuk.birak()
        return koltuk

    def satis_iptal(self, no: int) -> Satis:
        satis = self.satis_bul(no)
        if satis.iptal_edildi:
            raise GecersizIslemHatasi(f"{no} numaralı satış zaten iptal edilmiş.")
        if satis.odeme is not None:
            # Önce iade: iade başarısız olursa koltuk satılmış kalır.
            self.odeme_yontemi_bul(satis.odeme_kodu).iade_et(satis.odeme)
        satis.koltuk.iptal_et()
        satis.iptal_edildi = True
        return satis

    def satis_geri_yukle(self, no: int) -> Satis:
        """İptal edilmiş satışı aynı numarayla yeniden geçerli yapar.

        Ödeme aynı yöntemle ve aynı tutarla yeniden alınır; koltuk bu arada
        başkasına satıldıysa ödeme iade edilir ve hata verilir.
        """
        satis = self.satis_bul(no)
        if not satis.iptal_edildi:
            raise GecersizIslemHatasi(f"{no} numaralı satış iptal edilmemiş.")
        if satis.etkinlik.kalan_gun(self.bugun) < 0:
            raise GecersizIslemHatasi(f"{satis.etkinlik.ad} etkinliği geçmişte kaldı; bilet satılamaz.")
        yontem = self.odeme_yontemi_bul(satis.odeme_kodu)
        odeme_kaydi = yontem.odeme_al(satis.tutar, f"{satis.etkinlik.ad} / {satis.koltuk.kod}")
        try:
            satis.koltuk.sat()
        except BiletSistemiHatasi:
            yontem.iade_et(odeme_kaydi)
            raise
        satis.odeme = odeme_kaydi
        satis.iptal_edildi = False
        return satis

    # --- Rapor ---

    def toplam_ciro(self) -> Decimal:
        return yuvarla(sum((s.tutar for s in self.satislar()), Decimal("0")))

    def etkinlik_ozeti(self) -> List[Tuple[Etkinlik, int, Decimal]]:
        """Her etkinlik için (etkinlik, satılan bilet sayısı, ciro)."""
        ozet = []
        for etkinlik in self.etkinlikler():
            satislar = [s for s in self.satislar() if s.etkinlik is etkinlik]
            ciro = yuvarla(sum((s.tutar for s in satislar), Decimal("0")))
            ozet.append((etkinlik, len(satislar), ciro))
        return ozet
