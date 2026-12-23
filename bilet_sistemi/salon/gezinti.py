"""Iterator kalıbı: salon ağacındaki koltukları farklı sıralarla gezmek.

Salon bir Composite ağacıdır (salon → blok → sıra → koltuk). Koltukları
gezmek isteyen kod bu ağacın nasıl kurulduğunu bilmek zorunda kalmasın
diye gezinme işi iterator nesnelerine verilir. Aynı salon, yalnızca
farklı bir iterator istenerek farklı sırayla gezilebilir.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, Iterator, List

from bilet_sistemi.salon.koltuk import Koltuk, SalonBileseni


# [Iterator kalıbı] Rol: Iterator
# Koltukları tek tek veren ortak arayüz. Python'un for döngüsüyle
# kullanılabilsin diye __iter__ / __next__ protokolünü uygular;
# basa_don() ile aynı iterator yeniden kullanılabilir.
class KoltukIteratoru(ABC):

    def __iter__(self) -> KoltukIteratoru:
        return self

    @abstractmethod
    def __next__(self) -> Koltuk:
        """Sıradaki koltuğu verir; koltuk kalmadıysa StopIteration fırlatır."""

    @abstractmethod
    def basa_don(self) -> None:
        """Gezinmeyi ilk koltuğa geri sarar."""


# [Iterator kalıbı] Rol: ConcreteIterator
# Ağacı ekleniş sırasıyla, derinlik öncelikli gezer: A bloğunun 1. sırası,
# 2. sırası, ... sonra B bloğu. Bütün koltukları önceden bir listeye
# toplamaz; ağaçta nerede kaldığını bir yığında tutar ve her next()
# çağrısında yalnızca bir sonraki koltuğa kadar ilerler.
class SiraSiraIteratoru(KoltukIteratoru):

    def __init__(self, kok: SalonBileseni) -> None:
        self._kok = kok
        self._yigin: List[Iterator[SalonBileseni]] = []
        self.basa_don()

    def basa_don(self) -> None:
        self._yigin = [iter([self._kok])]

    def __next__(self) -> Koltuk:
        while self._yigin:
            try:
                bilesen = next(self._yigin[-1])
            except StopIteration:
                self._yigin.pop()
                continue
            if isinstance(bilesen, Koltuk):
                return bilesen
            # Koltuk değilse bir KoltukGrubu'dur: çocuklarına in.
            self._yigin.append(iter(bilesen.cocuklar()))
        raise StopIteration


# [Iterator kalıbı] Rol: ConcreteIterator
# Başka bir iterator'ın verdiği koltuklardan yalnızca satışa açık olanları
# geçirir. Hangi sırayla gezileceğini sardığı iterator belirler.
class BosKoltukIteratoru(KoltukIteratoru):

    def __init__(self, kaynak: KoltukIteratoru) -> None:
        self._kaynak = kaynak

    def basa_don(self) -> None:
        self._kaynak.basa_don()

    def __next__(self) -> Koltuk:
        for koltuk in self._kaynak:
            if koltuk.musait_mi():
                return koltuk
        raise StopIteration


# [Iterator kalıbı] Rol: ConcreteIterator
# Sahneye en yakın sıradan başlar: önce bütün blokların 1. sıraları,
# sonra 2. sıraları... Aynı sıra numarasında blok ve koltuk sırası korunur.
class SahneyeYakinIteratoru(KoltukIteratoru):

    def __init__(self, kok: SalonBileseni) -> None:
        self._kok = kok
        self._liste: List[Koltuk] = []
        self._konum = 0
        self.basa_don()

    def basa_don(self) -> None:
        # sorted() kararlıdır: aynı sira_no'daki koltuklar ağaçtaki sırasını korur.
        self._liste = sorted(SiraSiraIteratoru(self._kok), key=lambda k: k.sira_no)
        self._konum = 0

    def __next__(self) -> Koltuk:
        if self._konum >= len(self._liste):
            raise StopIteration
        koltuk = self._liste[self._konum]
        self._konum += 1
        return koltuk


# Menü 13'te kullanıcıya gösterilen gezinme sıraları (anahtar → açıklama).
GEZINME_SIRALARI: Dict[str, str] = {
    "sira": "Sıra sıra (blok blok)",
    "sahne": "Sahneye en yakından başlayarak",
    "bos": "Yalnızca boş koltuklar (sıra sıra)",
    "bos_sahne": "Yalnızca boş koltuklar (sahneye en yakından)",
}


# [Iterator kalıbı] Rol: Aggregate
# Koltuk koleksiyonu; kendisini gezecek iterator'ı üretir.
# for koltuk in salon: ... yazıldığında varsayılan (sıra sıra) iterator kullanılır.
class KoltukKoleksiyonu(ABC):

    @abstractmethod
    def olustur_iterator(self, sira: str = "sira") -> KoltukIteratoru:
        """İstenen gezinme sırasına göre yeni bir iterator döndürür."""

    def __iter__(self) -> KoltukIteratoru:
        return self.olustur_iterator()
