import math
from typing import Any

from .konfiguracja import pelna_nazwa_tabeli, polaczenie


def zapisz_rekord_w_bazie(record_id: int, dane_rekordu: dict[str, Any], conn=None) -> int:
    """Aktualizuje pola rekordu w bazie MS SQL i zwraca liczbę zmienionych wierszy."""
    kolumny = [col for col in dane_rekordu if col.lower() != "id"]
    if not kolumny:
        raise ValueError("Brak kolumn do aktualizacji.")
    for col in kolumny:
        if not col or "[" in col or "]" in col or "\x00" in col:
            raise ValueError(f"Nieprawidłowa nazwa kolumny: '{col}'")

    set_sql = ", ".join(f"[{col}] = ?" for col in kolumny)
    query = f"UPDATE {pelna_nazwa_tabeli()} SET {set_sql} WHERE [id] = ?"
    wartosci = [
        None if isinstance(dane_rekordu[col], float) and math.isnan(dane_rekordu[col]) else dane_rekordu[col]
        for col in kolumny
    ] + [int(record_id)]

    with polaczenie(conn) as db:
        cur = db.cursor()
        cur.execute(query, wartosci)
        if cur.rowcount == 0:
            raise LookupError(f"Nie znaleziono rekordu o ID {int(record_id)}.")
        db.commit()
        return cur.rowcount
