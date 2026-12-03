from typing import Any
from .konfiguracja import pelna_nazwa_tabeli, polaczenie


def _pobierz_slowniki(query: str, params: list[Any], conn=None) -> list[dict[str, Any]]:
    with polaczenie(conn) as db:
        cur = db.cursor()
        cur.execute(query, params)
        kolumny = [col[0] for col in cur.description] if cur.description else []
        return [dict(zip(kolumny, row)) for row in cur.fetchall()]


def pobierz_wskazniki(conn=None) -> list[str]:
    """Zwraca posortowaną listę unikalnych nazw wskaźników."""
    query = (
        f"SELECT DISTINCT [indicator_name] FROM {pelna_nazwa_tabeli()} "
        "WHERE [indicator_name] IS NOT NULL ORDER BY [indicator_name]"
    )
    with polaczenie(conn) as db:
        cur = db.cursor()
        cur.execute(query)
        return [row[0] for row in cur.fetchall()]


def pobierz_rekordy_wskaznika(indicator_name: str, conn=None) -> list[dict[str, Any]]:
    """Zwraca rekordy dla wskazanego indicator_name."""
    query = f"SELECT * FROM {pelna_nazwa_tabeli()} WHERE [indicator_name] = ? ORDER BY [id]"
    return _pobierz_slowniki(query, [indicator_name], conn=conn)


def pobierz_rekord_po_id(record_id: int, conn=None) -> dict[str, Any] | None:
    """Zwraca pojedynczy rekord po ID lub None."""
    query = f"SELECT * FROM {pelna_nazwa_tabeli()} WHERE [id] = ?"
    wyniki = _pobierz_slowniki(query, [int(record_id)], conn=conn)
    return wyniki[0] if wyniki else None
