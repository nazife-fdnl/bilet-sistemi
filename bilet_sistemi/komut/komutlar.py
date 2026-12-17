"""Command kalıbı: gişe işlemlerini nesneye çeviren komutlar ve işlem yöneticisi.

Her gişe işlemi (satın alma, koltuk tutma, koltuk bırakma, satış iptali) bir
komut nesnesidir: işi yapmayı (calistir) ve geri almayı (geri_al) kendisi bilir.
İşlem yöneticisi komutları çalıştırır, geçmişte saklar, geri alır ve yineler;
hangi komutun ne yaptığını bilmez.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, List, Optional, Sequence

from bilet_sistemi.hatalar import GecersizIslemHatasi

if TYPE_CHECKING:
    from bilet_sistemi.uygulama.gise import BiletGisesi
    from bilet_sistemi.uygulama.satis import Satis


# [Command kalıbı] Rol: Command
# Bütün gişe işlemlerinin ortak arayüzü.
class Komut(ABC):

    @property
    @abstractmethod
    def aciklama(self) -> str:
        """İşlem geçmişinde gösterilecek kısa açıklama."""

    @abstractmethod
    def calistir(self) -> None:
        """İşlemi yapar (yinelemede yeniden çağrılır)."""

    @abstractmethod
    def geri_al(self) -> None:
        """Yapılan işlemin tersini yapar."""


# [Command kalıbı] Rol: ConcreteCommand
# Bilet satın alma. Geri alınması satışı iptal eder, ödemeyi iade eder ve koltuğu
# satıştan önceki durumuna döndürür (önceden tutulmuşsa yeniden tutulur);
# yinelenmesi aynı satışı aynı numarayla geri getirir ve ödemeyi yeniden alır.
# Böylece bu satışa bağlı sonraki komutlar (ör. iptali) yinelemeden sonra da geçerli kalır.
class SatinAlKomutu(Komut):

    def __init__(self, gise: BiletGisesi, etkinlik_kodu: str, koltuk_kodu: str,
                 tarife: str = "standart", ekstralar: Sequence[str] = (),
                 odeme: str = "nakit") -> None:
        self._gise = gise  # Receiver
        self.etkinlik_kodu = etkinlik_kodu
        self.koltuk_kodu = koltuk_kodu
        self.tarife = tarife
        self.ekstralar = list(ekstralar)
        self.odeme = odeme
        self.satis: Optional[Satis] = None
        self._onceden_tutuluydu = False  # geri almada koltuğu eski durumuna döndürmek için

    @property
    def aciklama(self) -> str:
        if self.satis is None:
            return f"Satın alma: {self.etkinlik_kodu} {self.koltuk_kodu}"
        s = self.satis
        return (f"Satın alma: satış {s.no}, {s.etkinlik.ad} {s.koltuk.kod}, "
                f"{s.tutar} TL ({s.odeme.yontem if s.odeme else '-'})")

    def calistir(self) -> None:
        koltuk = self._gise.koltuk_bul(self.etkinlik_kodu, self.koltuk_kodu)
        onceki_durum = koltuk.durum_adi
        if self.satis is None:
            self.satis = self._gise.satin_al(self.etkinlik_kodu, self.koltuk_kodu,
                                             self.tarife, self.ekstralar, self.odeme)
        else:  # yineleme: geri alınmış satışı aynı numarayla geri getir
            self._gise.satis_geri_yukle(self.satis.no)
        self._onceden_tutuluydu = onceki_durum == "Tutuldu"

    def geri_al(self) -> None:
        self._gise.satis_iptal(self.satis.no)
        if self._onceden_tutuluydu:
            self._gise.koltuk_tut(self.etkinlik_kodu, self.koltuk_kodu)


# [Command kalıbı] Rol: ConcreteCommand
# Koltuk tutma; geri alınması koltuğu bırakır.
class KoltukTutKomutu(Komut):

    def __init__(self, gise: BiletGisesi, etkinlik_kodu: str, koltuk_kodu: str) -> None:
        self._gise = gise
        self.etkinlik_kodu = etkinlik_kodu
        self.koltuk_kodu = koltuk_kodu

    @property
    def aciklama(self) -> str:
        return f"Koltuk tutma: {self.etkinlik_kodu} {self.koltuk_kodu}"

    def calistir(self) -> None:
        self._gise.koltuk_tut(self.etkinlik_kodu, self.koltuk_kodu)

    def geri_al(self) -> None:
        self._gise.koltuk_birak(self.etkinlik_kodu, self.koltuk_kodu)


# [Command kalıbı] Rol: ConcreteCommand
# Tutulan koltuğu bırakma; geri alınması koltuğu yeniden tutar.
class KoltukBirakKomutu(Komut):

    def __init__(self, gise: BiletGisesi, etkinlik_kodu: str, koltuk_kodu: str) -> None:
        self._gise = gise
        self.etkinlik_kodu = etkinlik_kodu
        self.koltuk_kodu = koltuk_kodu

    @property
    def aciklama(self) -> str:
        return f"Koltuk bırakma: {self.etkinlik_kodu} {self.koltuk_kodu}"

    def calistir(self) -> None:
        self._gise.koltuk_birak(self.etkinlik_kodu, self.koltuk_kodu)

    def geri_al(self) -> None:
        self._gise.koltuk_tut(self.etkinlik_kodu, self.koltuk_kodu)


# [Command kalıbı] Rol: ConcreteCommand
# Satış iptali; geri alınması aynı satışı (aynı numarayla) yeniden geçerli
# yapar ve ödemeyi aynı yöntemle yeniden alır.
class SatisIptalKomutu(Komut):

    def __init__(self, gise: BiletGisesi, satis_no: int) -> None:
        self._gise = gise
        self.satis_no = satis_no

    @property
    def aciklama(self) -> str:
        return f"Satış iptali: satış {self.satis_no}"

    def calistir(self) -> None:
        self._gise.satis_iptal(self.satis_no)

    def geri_al(self) -> None:
        self._gise.satis_geri_yukle(self.satis_no)


# [Command kalıbı] Rol: Invoker
# Komutları çalıştırır ve iki yığında tutar: yapılanlar (geri alınabilir) ve
# geri alınanlar (yinelenebilir). Yeni bir komut çalışınca yinelenebilirler silinir.
# Başarısız olan komut geçmişe yazılmaz.
class IslemYoneticisi:

    def __init__(self) -> None:
        self._yapilanlar: List[Komut] = []
        self._geri_alinanlar: List[Komut] = []

    def calistir(self, komut: Komut) -> Komut:
        komut.calistir()
        self._yapilanlar.append(komut)
        self._geri_alinanlar.clear()
        return komut

    def geri_al(self) -> Komut:
        if not self._yapilanlar:
            raise GecersizIslemHatasi("Geri alınacak işlem yok.")
        komut = self._yapilanlar[-1]
        komut.geri_al()  # hata olursa komut geçmişte kalır
        self._yapilanlar.pop()
        self._geri_alinanlar.append(komut)
        return komut

    def yinele(self) -> Komut:
        if not self._geri_alinanlar:
            raise GecersizIslemHatasi("Yinelenecek işlem yok.")
        komut = self._geri_alinanlar[-1]
        komut.calistir()
        self._geri_alinanlar.pop()
        self._yapilanlar.append(komut)
        return komut

    def gecmis(self) -> List[Komut]:
        """Yapılan (geri alınabilir) komutlar, eskiden yeniye."""
        return list(self._yapilanlar)

    def yinelenebilirler(self) -> List[Komut]:
        """Geri alınmış (yinelenebilir) komutlar, en son geri alınan en sonda."""
        return list(self._geri_alinanlar)
