"""Ödeme yöntemleri: sistemin ödeme arayüzü ve sağlayıcı adaptörleri."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from bilet_sistemi.hatalar import GecersizIslemHatasi, OdemeReddedildiHatasi
from bilet_sistemi.odeme.harici import CuzdanHatasi, DijitalCuzdanApi, KartPosClient


@dataclass
class OdemeKaydi:
    """Alınmış bir ödemenin kaydı (kalıp rolü değildir)."""

    yontem: str
    tutar: Decimal
    referans: str
    iade_edildi: bool = False


# [Adapter kalıbı] Rol: Target
# Bilet sisteminin beklediği ödeme arayüzü. Gişe (Client) yalnızca bu arayüzü
# bilir; hangi sağlayıcının hangi kütüphaneyle çalıştığını bilmez.
class OdemeYontemi(ABC):

    @property
    @abstractmethod
    def ad(self) -> str:
        """Ödeme yönteminin kullanıcıya gösterilecek adı."""

    @abstractmethod
    def odeme_al(self, tutar: Decimal, aciklama: str) -> OdemeKaydi:
        """Tutarı tahsil eder; başarısızsa OdemeReddedildiHatasi fırlatır."""

    @abstractmethod
    def iade_et(self, kayit: OdemeKaydi) -> None:
        """Alınmış ödemeyi geri öder ve kaydı iade edildi olarak işaretler."""

    def _iade_edilebilir_mi(self, kayit: OdemeKaydi) -> None:
        if kayit.iade_edildi:
            raise GecersizIslemHatasi(f"{kayit.referans} numaralı ödeme zaten iade edilmiş.")


# Hedef arayüzü doğrudan uygulayan yöntem: dışarıdaki bir kütüphaneye
# bağlanmadığı için uyarlamaya gerek yoktur (Adapter rolü üstlenmez).
class NakitOdeme(OdemeYontemi):

    def __init__(self) -> None:
        self._sayac = 0

    @property
    def ad(self) -> str:
        return "Nakit"

    def odeme_al(self, tutar: Decimal, aciklama: str) -> OdemeKaydi:
        self._sayac += 1
        return OdemeKaydi(self.ad, tutar, f"NAKIT-{self._sayac:04d}")

    def iade_et(self, kayit: OdemeKaydi) -> None:
        self._iade_edilebilir_mi(kayit)
        kayit.iade_edildi = True


# [Adapter kalıbı] Rol: Adapter
# KartPos kütüphanesini OdemeYontemi arayüzüne uydurur:
# Decimal TL → kuruş (int), Türk lirası kodu, dict sonuç → OdemeKaydi veya hata.
class KartPosAdaptoru(OdemeYontemi):

    RED_SEBEPLERI = {
        "LIMIT_EXCEEDED": "kart işlem limiti aşıldı",
        "INVALID_AMOUNT": "geçersiz tutar",
        "UNSUPPORTED_CURRENCY": "para birimi desteklenmiyor",
    }

    def __init__(self, istemci: KartPosClient) -> None:
        self._istemci = istemci

    @property
    def ad(self) -> str:
        return "Kredi kartı"

    def odeme_al(self, tutar: Decimal, aciklama: str) -> OdemeKaydi:
        kurus = int((tutar * 100).to_integral_value(rounding=ROUND_HALF_UP))
        sonuc = self._istemci.charge(amount_minor=kurus, currency="TRY", reference=aciklama)
        if sonuc["status"] != "APPROVED":
            sebep = self.RED_SEBEPLERI.get(sonuc.get("reason", ""), sonuc.get("reason", "bilinmeyen hata"))
            raise OdemeReddedildiHatasi(f"Ödeme reddedildi ({self.ad}): {sebep}.")
        return OdemeKaydi(self.ad, tutar, sonuc["transaction_id"])

    def iade_et(self, kayit: OdemeKaydi) -> None:
        self._iade_edilebilir_mi(kayit)
        sonuc = self._istemci.refund(kayit.referans)
        if sonuc["status"] != "REFUNDED":
            raise GecersizIslemHatasi(f"{kayit.referans} iade edilemedi: {sonuc.get('reason')}.")
        kayit.iade_edildi = True


# [Adapter kalıbı] Rol: Adapter
# Dijital cüzdan kütüphanesini OdemeYontemi arayüzüne uydurur: iki adımlı
# başlat/onayla akışını tek çağrıda saklar, Decimal'i metne çevirir,
# CuzdanHatasi'nı sistemin hata türüne dönüştürür.
class DijitalCuzdanAdaptoru(OdemeYontemi):

    RED_SEBEPLERI = {
        "YETERSIZ_BAKIYE": "cüzdan bakiyesi yetersiz",
        "GECERSIZ_TUTAR": "geçersiz tutar",
    }

    def __init__(self, api: DijitalCuzdanApi) -> None:
        self._api = api

    @property
    def ad(self) -> str:
        return "Dijital cüzdan"

    def odeme_al(self, tutar: Decimal, aciklama: str) -> OdemeKaydi:
        try:
            jeton = self._api.islem_baslat(f"{tutar:.2f}", aciklama)
            self._api.islem_onayla(jeton)
        except CuzdanHatasi as hata:
            sebep = self.RED_SEBEPLERI.get(hata.kod, hata.kod)
            raise OdemeReddedildiHatasi(f"Ödeme reddedildi ({self.ad}): {sebep}.") from None
        return OdemeKaydi(self.ad, tutar, jeton)

    def iade_et(self, kayit: OdemeKaydi) -> None:
        self._iade_edilebilir_mi(kayit)
        try:
            self._api.islem_geri_al(kayit.referans)
        except CuzdanHatasi as hata:
            raise GecersizIslemHatasi(f"{kayit.referans} iade edilemedi: {hata.kod}.") from None
        kayit.iade_edildi = True
