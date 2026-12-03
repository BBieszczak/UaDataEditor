from .konfiguracja import pelna_nazwa_tabeli, polaczenie, zbuduj_connection_string
from .wczytywanie import pobierz_rekord_po_id, pobierz_rekordy_wskaznika, pobierz_wskazniki
from .zapis import zapisz_rekord_w_bazie

__all__ = [
    "pelna_nazwa_tabeli",
    "pobierz_rekord_po_id",
    "pobierz_rekordy_wskaznika",
    "pobierz_wskazniki",
    "polaczenie",
    "zapisz_rekord_w_bazie",
    "zbuduj_connection_string",
]
