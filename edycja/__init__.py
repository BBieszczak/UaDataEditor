from .walidacja import opis_typu_pola, waliduj_dane_rekordu, waliduj_wartosc

__all__ = [
    "opis_typu_pola",
    "waliduj_dane_rekordu",
    "waliduj_wartosc",
    "wybierz_wskaznik",
    "wybierz_rekord",
    "przeprowadz_edycje_wiersza",
    "uruchom_kreator_edycji",
    "uruchom_gui",
]


def __getattr__(name: str):
    """Leniwie ładuje starsze moduły desktopowe/konsolowe, gdy są wprost wywoływane."""
    if name in {"wybierz_wskaznik", "wybierz_rekord", "przeprowadz_edycje_wiersza", "uruchom_kreator_edycji"}:
        from . import kreator

        return getattr(kreator, name)
    if name == "uruchom_gui":
        from . import gui

        return getattr(gui, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
