from typing import Any

from .konfiguracja import pelna_nazwa_tabeli, polaczenie


def _wiersze_na_slowniki(cursor) -> list[dict[str, Any]]:
    if not cursor.description:
        return []
    kolumny = [col[0] for col in cursor.description]
    return [dict(zip(kolumny, wiersz)) for wiersz in cursor.fetchall()]


def pobierz_wskazniki(conn=None) -> list[str]:
    """Zwraca posortowaną listę unikalnych nazw wskaźników."""
    query = (
        f"SELECT DISTINCT [indicator_name] FROM {pelna_nazwa_tabeli()} "
        "WHERE [indicator_name] IS NOT NULL ORDER BY [indicator_name]"
    )
    with polaczenie(conn) as db:
        cur = db.cursor()
        cur.execute(query)
        return [wiersz[0] for wiersz in cur.fetchall()]


def pobierz_rekordy_wskaznika(indicator_name: str, conn=None) -> list[dict[str, Any]]:
    """Zwraca wszystkie rekordy dla wskazanego indicator_name."""
    query = f"SELECT * FROM {pelna_nazwa_tabeli()} WHERE [indicator_name] = ? ORDER BY [id]"
    with polaczenie(conn) as db:
        cur = db.cursor()
        cur.execute(query, [indicator_name])
        return _wiersze_na_slowniki(cur)


def pobierz_rekord_po_id(record_id: int, conn=None) -> dict[str, Any] | None:
    """Zwraca rekord o podanym ID lub None, jeśli nie istnieje."""
    query = f"SELECT * FROM {pelna_nazwa_tabeli()} WHERE [id] = ?"
    with polaczenie(conn) as db:
        cur = db.cursor()
        cur.execute(query, [int(record_id)])
        wyniki = _wiersze_na_slowniki(cur)
        return wyniki[0] if wyniki else None
