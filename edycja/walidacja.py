from collections.abc import Iterable, Mapping
from typing import Any

KOLUMNY_CALKOWITE = ("id", "order", "year")
KOLUMNY_PROCENTOWE = ("value_change_percent", "value_share_percent")


def waliduj_wartosc(new_value: str | None, col_name: str, col_type: Any = None) -> Any:
    """Sprawdza i konwertuje wartość tekstową na typ docelowy lub None."""
    if new_value is None or str(new_value).strip() == "":
        return None
    if col_name in KOLUMNY_CALKOWITE:
        try:
            return int(new_value)
        except ValueError:
            raise ValueError(f"Wymagana liczba całkowita dla '{col_name}', a podano '{new_value}'")
    if col_name in KOLUMNY_PROCENTOWE:
        czysta = str(new_value).replace("%", "").replace(",", ".").strip()
        try:
            return float(czysta)
        except ValueError:
            raise ValueError(f"Wymagana liczba (np. 15.5) dla '{col_name}', a podano '{new_value}'")
    return str(new_value)


def opis_typu_pola(col_name: str) -> str:
    """Zwraca podpowiedź formatu dla pola w formularzu WWW."""
    if col_name.lower() == "id":
        return "Tylko do odczytu (klucz główny)"
    if col_name in KOLUMNY_CALKOWITE:
        return "Liczba całkowita (puste = NULL)"
    if col_name in KOLUMNY_PROCENTOWE:
        return "Liczba lub procent, np. 15.5 lub -5,2% (puste = NULL)"
    return "Tekst (puste = NULL)"


def waliduj_dane_rekordu(
    dane_formularza: Mapping[str, Any],
    kolumny: Iterable[str],
) -> tuple[dict[str, Any], dict[str, str]]:
    """Waliduje edytowalne kolumny rekordu i zwraca (wartości, błędy_per_pole)."""
    zwalidowane: dict[str, Any] = {}
    bledy: dict[str, str] = {}

    for col in kolumny:
        if col.lower() == "id":
            continue
        raw = dane_formularza.get(col, "")
        try:
            zwalidowane[col] = waliduj_wartosc("" if raw is None else str(raw), col)
        except ValueError as exc:
            bledy[col] = str(exc)

    return zwalidowane, bledy
