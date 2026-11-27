from typing import Any
import pandas as pd

from .konfiguracja import KonfiguracjaBazy, otworz_polaczenie, pelna_nazwa_tabeli


def _wiersze_na_slowniki(cursor) -> list[dict[str, Any]]:
    """Mapuje wynik zapytania pyodbc na listę słowników z zachowaniem kolejności kolumn."""
    if not cursor.description:
        return []
    kolumny = [kolumna[0] for kolumna in cursor.description]
    return [dict(zip(kolumny, wiersz)) for wiersz in cursor.fetchall()]


def pobierz_wskazniki(
    conn=None,
    konfig: KonfiguracjaBazy | None = None,
) -> list[str]:
    """Zwraca posortowaną listę unikalnych nazw wskaźników (indicator_name)."""
    tabela = pelna_nazwa_tabeli(konfig)
    query = (
        f"SELECT DISTINCT [indicator_name] FROM {tabela} "
        "WHERE [indicator_name] IS NOT NULL ORDER BY [indicator_name]"
    )

    zamknij = conn is None
    polaczenie = conn if conn is not None else otworz_polaczenie(konfig)
    try:
        cursor = polaczenie.cursor()
        cursor.execute(query)
        return [wiersz[0] for wiersz in cursor.fetchall()]
    finally:
        if zamknij:
            polaczenie.close()


def pobierz_rekordy_wskaznika(
    indicator_name: str,
    conn=None,
    konfig: KonfiguracjaBazy | None = None,
) -> list[dict[str, Any]]:
    """Zwraca wszystkie rekordy przypisane do wybranego wskaźnika."""
    tabela = pelna_nazwa_tabeli(konfig)
    query = f"SELECT * FROM {tabela} WHERE [indicator_name] = ? ORDER BY [id]"

    zamknij = conn is None
    polaczenie = conn if conn is not None else otworz_polaczenie(konfig)
    try:
        cursor = polaczenie.cursor()
        cursor.execute(query, [indicator_name])
        return _wiersze_na_slowniki(cursor)
    finally:
        if zamknij:
            polaczenie.close()


def pobierz_rekord_po_id(
    record_id: int,
    conn=None,
    konfig: KonfiguracjaBazy | None = None,
) -> dict[str, Any] | None:
    """Zwraca pojedynczy rekord po jego bazodanowym ID albo None, gdy nie istnieje."""
    tabela = pelna_nazwa_tabeli(konfig)
    query = f"SELECT * FROM {tabela} WHERE [id] = ?"

    zamknij = conn is None
    polaczenie = conn if conn is not None else otworz_polaczenie(konfig)
    try:
        cursor = polaczenie.cursor()
        cursor.execute(query, [int(record_id)])
        wyniki = _wiersze_na_slowniki(cursor)
        return wyniki[0] if wyniki else None
    finally:
        if zamknij:
            polaczenie.close()


def wczytaj_tabele_dataframe(
    conn=None,
    konfig: KonfiguracjaBazy | None = None,
) -> pd.DataFrame:
    """Wczytuje całą tabelę do DataFrame na żądanie (pomocniczo dla starszych modułów)."""
    tabela = pelna_nazwa_tabeli(konfig)
    query = f"SELECT * FROM {tabela} ORDER BY [id]"

    zamknij = conn is None
    polaczenie = conn if conn is not None else otworz_polaczenie(konfig)
    try:
        cursor = polaczenie.cursor()
        cursor.execute(query)
        return pd.DataFrame(_wiersze_na_slowniki(cursor))
    finally:
        if zamknij:
            polaczenie.close()
