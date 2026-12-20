"""Composite kalıbının bileşik nesnesi (salon, blok, sıra) ve salon ağacını kuran yardımcı fonksiyon."""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Tuple

from bilet_sistemi.hatalar import GecersizIslemHatasi
from bilet_sistemi.salon.gezinti import (
    BosKoltukIteratoru,
    KoltukIteratoru,
    KoltukKoleksiyonu,
    SahneyeYakinIteratoru,
    SiraSiraIteratoru,
)
from bilet_sistemi.salon.koltuk import Koltuk, SalonBileseni


# [Composite kalıbı] Rol: Composite
# Başka bileşenleri (alt gruplar veya koltuklar) içeren düğüm.
# Salon → blok → sıra → koltuk ağacındaki salon, blok ve sıra bu sınıftır;
# aralarındaki fark yalnızca 'tur' alanıdır.
# Hesaplamaları kendisi yapmaz, çocuklarına sorup sonuçları toplar.
#
# [Iterator kalıbı] Rol: ConcreteAggregate
# Kendi alt ağacını gezecek iterator'ı olustur_iterator() ile üretir;
# koltukları gezen kod ağacın iç yapısını (_cocuklar) görmez.
class KoltukGrubu(SalonBileseni, KoltukKoleksiyonu):

    def __init__(self, ad: str, tur: str) -> None:
        self._ad = ad
        self.tur = tur  # Örn. "Salon", "Blok", "Sıra"
        self._cocuklar: List[SalonBileseni] = []

    @property
    def ad(self) -> str:
        return self._ad

    def ekle(self, bilesen: SalonBileseni) -> None:
        if bilesen is self or (isinstance(bilesen, KoltukGrubu) and bilesen._icerir(self)):
            raise GecersizIslemHatasi(f"{self.ad}: bir grup kendi içine eklenemez.")
        if any(bilesen is c for c in self._cocuklar):
            raise GecersizIslemHatasi(f"{self.ad}: {bilesen.ad} zaten bu grupta.")
        self._cocuklar.append(bilesen)

    def _icerir(self, aranan: SalonBileseni) -> bool:
        """aranan bileşen bu grubun altında (herhangi bir derinlikte) var mı?"""
        for cocuk in self._cocuklar:
            if cocuk is aranan or (isinstance(cocuk, KoltukGrubu) and cocuk._icerir(aranan)):
                return True
        return False

    def cikar(self, bilesen: SalonBileseni) -> None:
        self._cocuklar.remove(bilesen)

    def cocuklar(self) -> List[SalonBileseni]:
        return list(self._cocuklar)

    def kapasite(self) -> int:
        return sum(cocuk.kapasite() for cocuk in self._cocuklar)

    def bos_koltuk_sayisi(self) -> int:
        return sum(cocuk.bos_koltuk_sayisi() for cocuk in self._cocuklar)

    def koltuklar(self) -> List[Koltuk]:
        sonuc: List[Koltuk] = []
        for cocuk in self._cocuklar:
            sonuc.extend(cocuk.koltuklar())
        return sonuc

    def koltuk_bul(self, kod: str) -> Optional[Koltuk]:
        """Kodu verilen koltuğu bu grubun içinde arar; yoksa None döner.

        Iterator koltukları tek tek verdiği için aranan bulununca gezinme durur.
        """
        for koltuk in self:
            if koltuk.kod == kod:
                return koltuk
        return None

    # --- Iterator (ConcreteAggregate) metodu ---

    def olustur_iterator(self, sira: str = "sira") -> KoltukIteratoru:
        """Gezinme sırasına göre iterator üretir (anahtarlar: GEZINME_SIRALARI)."""
        if sira == "sira":
            return SiraSiraIteratoru(self)
        if sira == "sahne":
            return SahneyeYakinIteratoru(self)
        if sira == "bos":
            return BosKoltukIteratoru(SiraSiraIteratoru(self))
        if sira == "bos_sahne":
            return BosKoltukIteratoru(SahneyeYakinIteratoru(self))
        raise GecersizIslemHatasi(f"'{sira}' diye bir gezinme sırası yok.")

    def __repr__(self) -> str:
        return f"{self.tur}({self.ad}, {self.bos_koltuk_sayisi()}/{self.kapasite()} boş)"


# Salon ağacını tek çağrıyla kurmak için yardımcı fonksiyon (kalıp rolü değildir).
def salon_olustur(
    ad: str,
    bloklar: Dict[str, Tuple[int, int]],
    vip_bloklar: Iterable[str] = (),
) -> KoltukGrubu:
    """Salon → blok → sıra → koltuk ağacını kurar.

    bloklar: blok adı → (sıra sayısı, sıra başına koltuk sayısı)
    vip_bloklar: koltukları "vip" kategorisinde olacak blokların adları
    Koltuk kodları "Blok-Sıra-Numara" biçimindedir, örn. "A-2-5".
    """
    vip = set(vip_bloklar)
    salon = KoltukGrubu(ad, "Salon")
    for blok_adi, (sira_sayisi, koltuk_sayisi) in bloklar.items():
        blok = KoltukGrubu(blok_adi, "Blok")
        kategori = "vip" if blok_adi in vip else "standart"
        for sira_no in range(1, sira_sayisi + 1):
            sira = KoltukGrubu(f"{blok_adi}-{sira_no}", "Sıra")
            for numara in range(1, koltuk_sayisi + 1):
                sira.ekle(Koltuk(f"{blok_adi}-{sira_no}-{numara}", sira_no, kategori))
            blok.ekle(sira)
        salon.ekle(blok)
    return salon
