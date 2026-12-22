"""Template Method kalıbı: satış raporunun iskeleti ve biçimleri.

Her rapor aynı adımlarla oluşur: başlık → her satış için bir satır →
(isteğe bağlı) etkinlik özeti → toplam. Bu sıra SatisRaporu.olustur()
içinde bir kez yazılır; biçimler (düz metin, CSV, Markdown) yalnızca
adımların nasıl yazılacağını belirler.
"""

from __future__ import annotations

import csv
import io
from abc import ABC, abstractmethod
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Optional, Sequence, Tuple, Type

from bilet_sistemi.para import yuvarla

try:  # typing.final Python 3.8+ içindedir; yalnızca okuyucuya ve tip denetleyiciye bilgi verir.
    from typing import final
except ImportError:  # pragma: no cover
    def final(f):  # type: ignore
        return f

if TYPE_CHECKING:  # Döngüsel içe aktarmayı önlemek için yalnızca tip ipucu olarak.
    from bilet_sistemi.uygulama.gise import BiletGisesi
    from bilet_sistemi.uygulama.satis import Satis


# [Template Method kalıbı] Rol: AbstractClass
# olustur() şablon metottur: adımların sırasını belirler ve alt sınıflarda
# yeniden yazılmaz. Soyut adımlar (baslik, satis_satiri, toplam_satirlari)
# her biçimde zorunludur; kanca (hook) adımlar (satis_dahil_mi, ozet_satirlari,
# bos_rapor_satiri) varsayılan davranışa sahiptir, isteyen biçim değiştirir.
class SatisRaporu(ABC):

    @property
    @abstractmethod
    def uzanti(self) -> str:
        """Dosya uzantısı, örn. 'txt'."""

    @final
    def olustur(self, gise: BiletGisesi) -> str:
        """Şablon metot: raporu her biçim için aynı sırayla kurar."""
        satislar = [s for s in gise.satislar(iptaller_dahil=True) if self.satis_dahil_mi(s)]
        satirlar: List[str] = list(self.baslik())
        for satis in satislar:
            satirlar.append(self.satis_satiri(satis))
        if not satislar:
            bos = self.bos_rapor_satiri()
            if bos is not None:
                satirlar.append(bos)
        satirlar.extend(self.ozet_satirlari(gise))
        gecerli = [s for s in satislar if not s.iptal_edildi]
        ciro = yuvarla(sum((s.tutar for s in gecerli), Decimal("0")))
        satirlar.extend(self.toplam_satirlari(len(gecerli), ciro))
        return "\n".join(satirlar) + "\n"

    @final
    def dosyaya_yaz(self, gise: BiletGisesi, yol: Path) -> Path:
        """Raporu oluşturup dosyaya yazar; yazılan dosyanın yolunu döndürür."""
        yol.write_text(self.olustur(gise), encoding=self.dosya_kodlamasi())
        return yol

    # --- Soyut adımlar: her biçim yazmak zorunda ---

    @abstractmethod
    def baslik(self) -> List[str]:
        """Raporun başındaki satırlar."""

    @abstractmethod
    def satis_satiri(self, satis: Satis) -> str:
        """Bir satışın rapordaki satırı."""

    @abstractmethod
    def toplam_satirlari(self, bilet_sayisi: int, ciro: Decimal) -> List[str]:
        """Raporun sonundaki toplam satırları (yalnızca geçerli satışlar sayılır)."""

    # --- Kanca (hook) adımlar: varsayılanı var, isteyen biçim değiştirir ---

    def satis_dahil_mi(self, satis: Satis) -> bool:
        """Bu satış rapora girsin mi? Varsayılan: iptaller dahil hepsi."""
        return True

    def ozet_satirlari(self, gise: BiletGisesi) -> List[str]:
        """Satışlarla toplam arasına girecek ek satırlar. Varsayılan: yok."""
        return []

    def bos_rapor_satiri(self) -> Optional[str]:
        """Hiç satış yoksa yazılacak satır. Varsayılan: hiçbir şey."""
        return None

    def dosya_kodlamasi(self) -> str:
        """Dosyaya yazarken kullanılacak karakter kodlaması. Varsayılan: UTF-8."""
        return "utf-8"


def _odeme_adi(satis: Satis) -> str:
    return satis.odeme.yontem if satis.odeme else "-"


# [Template Method kalıbı] Rol: ConcreteClass
# Ekranda ve .txt dosyasında okunacak, sütunları hizalı düz metin rapor.
# Kancalardan ikisini kullanır: etkinlik bazında özet ve "Henüz satış yok." satırı.
class MetinRaporu(SatisRaporu):

    @property
    def uzanti(self) -> str:
        return "txt"

    def baslik(self) -> List[str]:
        return ["No  Etkinlik                  Koltuk  Tarife        Tutar      Ödeme            Durum"]

    def satis_satiri(self, satis: Satis) -> str:
        durum = "İPTAL" if satis.iptal_edildi else "Geçerli"
        return (f"{satis.no:<3} {satis.etkinlik.ad[:24]:<25} {satis.koltuk.kod:<7} {satis.tarife:<12} "
                f"{str(satis.tutar):>9} TL  {_odeme_adi(satis):<15}  {durum}")

    def bos_rapor_satiri(self) -> Optional[str]:
        return "Henüz satış yok."

    def ozet_satirlari(self, gise: BiletGisesi) -> List[str]:
        satirlar = ["", "Etkinlik bazında:"]
        for etkinlik, adet, ciro in gise.etkinlik_ozeti():
            satirlar.append(f"  {etkinlik.kod} {etkinlik.ad:<27} {adet:>3} bilet  {str(ciro):>9} TL")
        return satirlar

    def toplam_satirlari(self, bilet_sayisi: int, ciro: Decimal) -> List[str]:
        return [f"Toplam ciro: {ciro} TL"]


# [Template Method kalıbı] Rol: ConcreteClass
# Hesap tablosu programlarında açılacak CSV. Virgül veya tırnak içeren
# alanlar csv modülüyle kaçırılır; tutarlar noktalı ondalıkla yazılır.
class CsvRaporu(SatisRaporu):

    @property
    def uzanti(self) -> str:
        return "csv"

    @staticmethod
    def _csv_satiri(alanlar: Sequence[object]) -> str:
        tampon = io.StringIO()
        csv.writer(tampon, lineterminator="").writerow(alanlar)
        return tampon.getvalue()

    def baslik(self) -> List[str]:
        return [self._csv_satiri(["no", "etkinlik_kodu", "etkinlik", "koltuk", "tarife",
                                  "ekstralar", "tutar", "odeme", "durum"])]

    def satis_satiri(self, satis: Satis) -> str:
        return self._csv_satiri([
            satis.no, satis.etkinlik.kod, satis.etkinlik.ad, satis.koltuk.kod, satis.tarife,
            "+".join(satis.ekstralar), satis.tutar, _odeme_adi(satis),
            "iptal" if satis.iptal_edildi else "gecerli",
        ])

    def toplam_satirlari(self, bilet_sayisi: int, ciro: Decimal) -> List[str]:
        return [self._csv_satiri(["TOPLAM", "", "", bilet_sayisi, "", "", ciro, "", ""])]

    def dosya_kodlamasi(self) -> str:
        # BOM'lu UTF-8: Excel Türkçe karakterleri (ş, ğ, İ) ancak böyle doğru gösterir.
        return "utf-8-sig"


# [Template Method kalıbı] Rol: ConcreteClass
# Paylaşmak için Markdown tablosu. satis_dahil_mi kancasını değiştirir:
# iptal edilen satışlar bu raporda gösterilmez.
class MarkdownRaporu(SatisRaporu):

    @property
    def uzanti(self) -> str:
        return "md"

    def baslik(self) -> List[str]:
        return ["# Satış raporu", "",
                "| No | Etkinlik | Koltuk | Tarife | Tutar (TL) | Ödeme |",
                "|---:|---|---|---|---:|---|"]

    def satis_dahil_mi(self, satis: Satis) -> bool:
        return not satis.iptal_edildi

    def satis_satiri(self, satis: Satis) -> str:
        ad = satis.etkinlik.ad.replace("|", "/")
        return (f"| {satis.no} | {ad} | {satis.koltuk.kod} | {satis.tarife} | "
                f"{satis.tutar} | {_odeme_adi(satis)} |")

    def toplam_satirlari(self, bilet_sayisi: int, ciro: Decimal) -> List[str]:
        return ["", f"**Toplam:** {bilet_sayisi} bilet, {ciro} TL"]


# Menüde gösterilen biçimler (anahtar → (görünen ad, sınıf)).
RAPOR_BICIMLERI: Dict[str, Tuple[str, Type[SatisRaporu]]] = {
    "metin": ("Düz metin (.txt)", MetinRaporu),
    "csv": ("CSV - Excel (.csv)", CsvRaporu),
    "markdown": ("Markdown, iptaller hariç (.md)", MarkdownRaporu),
}
