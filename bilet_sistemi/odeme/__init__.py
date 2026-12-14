"""Adapter kalıbı: farklı arayüzlü ödeme sağlayıcılarını tek ödeme arayüzüne uydurma."""

from bilet_sistemi.odeme.harici import CuzdanHatasi, DijitalCuzdanApi, KartPosClient
from bilet_sistemi.odeme.yontemler import (
    DijitalCuzdanAdaptoru,
    KartPosAdaptoru,
    NakitOdeme,
    OdemeKaydi,
    OdemeYontemi,
)

__all__ = [
    "OdemeYontemi", "OdemeKaydi", "NakitOdeme", "KartPosAdaptoru", "DijitalCuzdanAdaptoru",
    "KartPosClient", "DijitalCuzdanApi", "CuzdanHatasi",
]
