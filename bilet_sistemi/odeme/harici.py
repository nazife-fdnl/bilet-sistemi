"""Ödeme sağlayıcılarının hazır kütüphanelerini taklit eden simülasyon.

Gerçek bir projede bu sınıflar sağlayıcıların gönderdiği SDK'lardır: kodu bize
ait değildir ve değiştirilemez. Burada gerçek bir bankaya bağlanılmadığı için
davranışları bellekte simüle edilir. Arayüzleri bilerek bizimkinden farklıdır:

- KartPosClient: İngilizce metot adları, tutarı kuruş (int) olarak alır,
  sonucu sözlük (dict) olarak döndürür.
- DijitalCuzdanApi: iki adımlı akış (başlat + onayla), tutarı metin olarak
  alır ("123.45"), hata durumunda kendi istisnasını fırlatır.

Simülasyon sadedir: cüzdanda tek bir müşteri bakiyesi tutulur (gişede her ödeme
aynı demo cüzdanından alınır).
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Dict


# [Adapter kalıbı] Rol: Adaptee
# Sanal POS sağlayıcısının (simüle) istemci kütüphanesi.
class KartPosClient:

    def __init__(self, merchant_id: str, limit_minor: int = 2_000_000) -> None:
        self.merchant_id = merchant_id
        self.limit_minor = limit_minor  # tek işlem üst sınırı, kuruş (varsayılan 20.000 TL)
        self._transactions: Dict[str, Dict] = {}
        self._counter = 0

    def charge(self, amount_minor: int, currency: str, reference: str) -> Dict:
        if currency != "TRY":
            return {"status": "DECLINED", "reason": "UNSUPPORTED_CURRENCY"}
        if amount_minor <= 0:
            return {"status": "DECLINED", "reason": "INVALID_AMOUNT"}
        if amount_minor > self.limit_minor:
            return {"status": "DECLINED", "reason": "LIMIT_EXCEEDED"}
        self._counter += 1
        transaction_id = f"KP-{self._counter:06d}"
        self._transactions[transaction_id] = {
            "amount_minor": amount_minor, "reference": reference, "refunded": False}
        return {"status": "APPROVED", "transaction_id": transaction_id, "amount_minor": amount_minor}

    def refund(self, transaction_id: str) -> Dict:
        transaction = self._transactions.get(transaction_id)
        if transaction is None:
            return {"status": "ERROR", "reason": "UNKNOWN_TRANSACTION"}
        if transaction["refunded"]:
            return {"status": "ERROR", "reason": "ALREADY_REFUNDED"}
        transaction["refunded"] = True
        return {"status": "REFUNDED", "transaction_id": transaction_id}


class CuzdanHatasi(Exception):
    """Dijital cüzdan kütüphanesinin kendi hata türü (simüle)."""

    def __init__(self, kod: str) -> None:
        super().__init__(kod)
        self.kod = kod


# [Adapter kalıbı] Rol: Adaptee
# Dijital cüzdan sağlayıcısının (simüle) kütüphanesi. Müşterinin cüzdan
# bakiyesini tutar; ödeme önce başlatılır, sonra onaylanır.
class DijitalCuzdanApi:

    def __init__(self, magaza_kodu: str, musteri_bakiyesi: str = "3000.00") -> None:
        self.magaza_kodu = magaza_kodu
        self._bakiye = Decimal(musteri_bakiyesi)
        self._islemler: Dict[str, Dict] = {}
        self._sayac = 0

    @property
    def bakiye(self) -> str:
        return f"{self._bakiye:.2f}"

    def islem_baslat(self, tutar_metin: str, aciklama: str) -> str:
        try:
            tutar = Decimal(tutar_metin)
        except InvalidOperation:
            raise CuzdanHatasi("GECERSIZ_TUTAR") from None
        if tutar <= 0:
            raise CuzdanHatasi("GECERSIZ_TUTAR")
        self._sayac += 1
        jeton = f"CZ-{self._sayac:05d}"
        self._islemler[jeton] = {"tutar": tutar, "aciklama": aciklama, "durum": "BEKLIYOR"}
        return jeton

    def islem_onayla(self, jeton: str) -> None:
        islem = self._islem(jeton)
        if islem["durum"] != "BEKLIYOR":
            raise CuzdanHatasi("ISLEM_ONAYLANAMAZ")
        if islem["tutar"] > self._bakiye:
            islem["durum"] = "REDDEDILDI"
            raise CuzdanHatasi("YETERSIZ_BAKIYE")
        self._bakiye -= islem["tutar"]
        islem["durum"] = "TAMAMLANDI"

    def islem_geri_al(self, jeton: str) -> None:
        islem = self._islem(jeton)
        if islem["durum"] != "TAMAMLANDI":
            raise CuzdanHatasi("GERI_ALINAMAZ")
        self._bakiye += islem["tutar"]
        islem["durum"] = "GERI_ALINDI"

    def _islem(self, jeton: str) -> Dict:
        if jeton not in self._islemler:
            raise CuzdanHatasi("ISLEM_YOK")
        return self._islemler[jeton]
