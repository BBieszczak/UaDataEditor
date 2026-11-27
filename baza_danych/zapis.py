import math
from typing import Any
import pandas as pd

from .konfiguracja import KonfiguracjaBazy, otworz_polaczenie, pelna_nazwa_tabeli


def _waliduj_nazwe_kolumny(kolumna: str) -> str:
    """Zapobiega wyjściu poza nawiasy kwadratowe w nazwie kolumny SQL."""
    if not kolumna or "[" in kolumna or "]" in kolumna or "\x00" in kolumna:
        raise ValueError(f"Nieprawidłowa nazwa kolumny: '{kolumna}'")
    return kolumna


def _normalizuj_wartosc_sql(val: Any) -> Any:
    """Konwertuje wartości NaN/numpy na natywne typy Pythona lub None (SQL NULL)."""
    if val is None:
        return None
    if isinstance(val, float) and math.isnan(val):
        return None
    if not isinstance(val, (list, dict, tuple, set)) and pd.isna(val):
        return None
    if hasattr(val, "item"):
        return val.item()
    return val


def zapisz_rekord_w_bazie(
    record_id: int,
    dane_rekordu: dict[str, Any],
    conn=None,
    konfig: KonfiguracjaBazy | None = None,
) -> int:
    """Aktualizuje pola wskazanego rekordu w bazie MS SQL i zwraca liczbę zmienionych wierszy."""
    kolumny_do_zmiany = [
        _waliduj_nazwe_kolumny(col)
        for col in dane_rekordu.keys()
        if col.lower() != "id"
    ]
    if not kolumny_do_zmiany:
        raise ValueError("Brak kolumn do aktualizacji.")

    tabela = pelna_nazwa_tabeli(konfig)
    set_clause = ", ".join(f"[{col}] = ?" for col in kolumny_do_zmiany)
    query = f"UPDATE {tabela} SET {set_clause} WHERE [id] = ?"

    wartosci = [_normalizuj_wartosc_sql(dane_rekordu[col]) for col in kolumny_do_zmiany]
    wartosci.append(int(record_id))

    zamknij = conn is None
    polaczenie = conn if conn is not None else otworz_polaczenie(konfig)
    try:
        cursor = polaczenie.cursor()
        cursor.execute(query, wartosci)
        if cursor.rowcount == 0:
            polaczenie.rollback()
            raise LookupError(f"Nie znaleziono rekordu o ID {int(record_id)}.")
        polaczenie.commit()
        return cursor.rowcount
    except Exception:
        try:
            polaczenie.rollback()
        except Exception:
            pass
        raise
    finally:
        if zamknij:
            polaczenie.close()


def zapisz_zmiany_w_bazie(
    df: pd.DataFrame,
    row_idx: int,
    conn=None,
    konfig: KonfiguracjaBazy | None = None,
) -> int:
    """Adapter kompatybilnościowy zapisujący wiersz DataFrame poprzez zapisz_rekord_w_bazie."""
    record_id = int(df.at[row_idx, "id"])
    dane_rekordu = {
        col: df.at[row_idx, col]
        for col in df.columns
        if col.lower() != "id"
    }
    return zapisz_rekord_w_bazie(record_id, dane_rekordu, conn=conn, konfig=konfig)
