"""State kalıbı: koltuk durumlarının arayüzü ve somut durumlar.

Arayüz ve üç somut durum aynı dosyadadır: durumlar birbirine geçiş yaptığı
için ayrı dosyalarda olsalar birbirlerini içe aktarırken döngü oluşurdu.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from bilet_sistemi.hatalar import GecersizIslemHatasi

if TYPE_CHECKING:  # Yalnızca tür denetimi için; çalışma anında döngüsel içe aktarmayı önler.
    from bilet_sistemi.salon.koltuk import Koltuk


# [State kalıbı] Rol: State
# Koltuğun bulunabileceği her durumun uyması gereken ortak arayüz.
# Koltuk (Context) bir işlem istendiğinde işi o anki durum nesnesine devreder.
class KoltukDurumu(ABC):

    @property
    @abstractmethod
    def ad(self) -> str:
        """Durumun kullanıcıya gösterilecek adı."""

    @abstractmethod
    def musait_mi(self) -> bool:
        """Koltuk bu durumdayken satışa açık mı?"""

    @abstractmethod
    def satilabilir_mi(self) -> bool:
        """Koltuk bu durumdayken satılabilir mi? (Boş ve Tutuldu: evet)"""

    @abstractmethod
    def tut(self, koltuk: Koltuk) -> None:
        """Koltuğu geçici olarak ayırır."""

    @abstractmethod
    def sat(self, koltuk: Koltuk) -> None:
        """Koltuğun satışını tamamlar."""

    @abstractmethod
    def birak(self, koltuk: Koltuk) -> None:
        """Geçici ayırmayı kaldırır."""

    @abstractmethod
    def iptal_et(self, koltuk: Koltuk) -> None:
        """Satışı iptal eder, koltuğu yeniden satışa açar."""


# [State kalıbı] Rol: ConcreteState
# Boş koltuk: tutulabilir veya doğrudan satılabilir.
class BosDurum(KoltukDurumu):

    @property
    def ad(self) -> str:
        return "Boş"

    def musait_mi(self) -> bool:
        return True

    def satilabilir_mi(self) -> bool:
        return True

    def tut(self, koltuk: Koltuk) -> None:
        koltuk.durumu_degistir(TutulduDurum())

    def sat(self, koltuk: Koltuk) -> None:
        koltuk.durumu_degistir(SatildiDurum())

    def birak(self, koltuk: Koltuk) -> None:
        raise GecersizIslemHatasi(f"{koltuk.kod}: boş koltuk bırakılamaz, zaten tutulmamış.")

    def iptal_et(self, koltuk: Koltuk) -> None:
        raise GecersizIslemHatasi(f"{koltuk.kod}: boş koltuğun iptal edilecek satışı yok.")


# [State kalıbı] Rol: ConcreteState
# Geçici olarak tutulmuş koltuk: satılabilir veya bırakılabilir.
class TutulduDurum(KoltukDurumu):

    @property
    def ad(self) -> str:
        return "Tutuldu"

    def musait_mi(self) -> bool:
        return False

    def satilabilir_mi(self) -> bool:
        return True

    def tut(self, koltuk: Koltuk) -> None:
        raise GecersizIslemHatasi(f"{koltuk.kod}: koltuk zaten tutulmuş.")

    def sat(self, koltuk: Koltuk) -> None:
        koltuk.durumu_degistir(SatildiDurum())

    def birak(self, koltuk: Koltuk) -> None:
        koltuk.durumu_degistir(BosDurum())

    def iptal_et(self, koltuk: Koltuk) -> None:
        raise GecersizIslemHatasi(f"{koltuk.kod}: tutulan koltuk henüz satılmadı; iptal yerine bırakın.")


# [State kalıbı] Rol: ConcreteState
# Satılmış koltuk: yalnızca satışı iptal edilebilir.
class SatildiDurum(KoltukDurumu):

    @property
    def ad(self) -> str:
        return "Satıldı"

    def musait_mi(self) -> bool:
        return False

    def satilabilir_mi(self) -> bool:
        return False

    def tut(self, koltuk: Koltuk) -> None:
        raise GecersizIslemHatasi(f"{koltuk.kod}: satılmış koltuk tutulamaz.")

    def sat(self, koltuk: Koltuk) -> None:
        raise GecersizIslemHatasi(f"{koltuk.kod}: koltuk zaten satılmış.")

    def birak(self, koltuk: Koltuk) -> None:
        raise GecersizIslemHatasi(f"{koltuk.kod}: satılmış koltuk bırakılamaz; iptal edin.")

    def iptal_et(self, koltuk: Koltuk) -> None:
        koltuk.durumu_degistir(BosDurum())
