"""Composite kalıbı: salon → blok → sıra → koltuk ağacı; Iterator kalıbı: bu ağacı gezmek."""

from bilet_sistemi.salon.gezinti import (
    GEZINME_SIRALARI,
    BosKoltukIteratoru,
    KoltukIteratoru,
    KoltukKoleksiyonu,
    SahneyeYakinIteratoru,
    SiraSiraIteratoru,
)
from bilet_sistemi.salon.koltuk import Koltuk, SalonBileseni
from bilet_sistemi.salon.koltuk_grubu import KoltukGrubu, salon_olustur

__all__ = [
    "SalonBileseni", "Koltuk", "KoltukGrubu", "salon_olustur",
    "KoltukIteratoru", "SiraSiraIteratoru", "BosKoltukIteratoru", "SahneyeYakinIteratoru",
    "KoltukKoleksiyonu", "GEZINME_SIRALARI",
]
