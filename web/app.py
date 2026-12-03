import math
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from baza_danych import (
    pobierz_rekord_po_id,
    pobierz_rekordy_wskaznika,
    pobierz_wskazniki,
    zapisz_rekord_w_bazie,
)
from edycja.walidacja import opis_typu_pola, waliduj_dane_rekordu

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def _formatuj_wartosc_pola(val: Any) -> str:
    """Konwertuje wartość z bazy danych na tekst wyświetlany w formularzu HTML."""
    if val is None:
        return ""
    if isinstance(val, float) and math.isnan(val):
        return ""
    return str(val)


def _czy_pole_wieloliniowe(col_name: str, val_str: str) -> bool:
    """Określa, czy pole formularza powinno być renderowane jako textarea."""
    dolna = col_name.lower()
    if dolna.startswith(("description", "info", "opis")):
        return True
    return len(val_str) > 80 or "\n" in val_str


def _buduj_pola_formularza(
    kolumny: list[str],
    wartosci_zrodlowe: dict[str, Any],
    bledy: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Przygotowuje strukturę pól przekazywaną do szablonu formularza edycji."""
    bledy = bledy or {}
    pola = []
    for col in kolumny:
        wartosc = _formatuj_wartosc_pola(wartosci_zrodlowe.get(col))
        pola.append(
            {
                "nazwa": col,
                "wartosc": wartosc,
                "tylko_odczyt": col.lower() == "id",
                "wieloliniowe": _czy_pole_wieloliniowe(col, wartosc),
                "wskazowka": opis_typu_pola(col),
                "blad": bledy.get(col),
            }
        )
    return pola


def _url_listy(wskaznik: str | None = None, zapisano: int | None = None) -> str:
    """Buduje bezpieczny adres powrotny na stronę główną z parametrami zapytania."""
    parametry: dict[str, str | int] = {}
    if wskaznik:
        parametry["wskaznik"] = wskaznik
    if zapisano is not None:
        parametry["zapisano"] = zapisano
    if not parametry:
        return "/"
    return f"/?{urlencode(parametry)}"


def create_app() -> FastAPI:
    """Tworzy i konfiguruje instancję aplikacji webowej FastAPI."""
    aplikacja = FastAPI(title="Edytor Bazy D_UKR")
    aplikacja.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @aplikacja.get("/health")
    def healthcheck() -> dict[str, str]:
        return {"status": "ok"}

    @aplikacja.get("/", response_class=HTMLResponse)
    def strona_glowna(
        request: Request,
        wskaznik: str | None = None,
        zapisano: int | None = None,
    ):
        wybrany_wskaznik = (wskaznik or "").strip()
        wskazniki: list[str] = []
        rekordy: list[dict[str, Any]] = []
        blad_bazy: str | None = None
        status_code = 200

        try:
            wskazniki = pobierz_wskazniki()
            if wybrany_wskaznik:
                rekordy = pobierz_rekordy_wskaznika(wybrany_wskaznik)
        except Exception as exc:
            blad_bazy = str(exc)
            status_code = 503

        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "tytul": "Zarządzanie Bazą D_UKR",
                "wskazniki": wskazniki,
                "wybrany_wskaznik": wybrany_wskaznik,
                "rekordy": rekordy,
                "zapisano": zapisano,
                "blad_bazy": blad_bazy,
            },
            status_code=status_code,
        )

    @aplikacja.get("/rekord/{record_id}", response_class=HTMLResponse)
    def formularz_edycji(
        request: Request,
        record_id: int,
        wskaznik: str | None = None,
    ):
        try:
            rekord = pobierz_rekord_po_id(record_id)
        except Exception as exc:
            return templates.TemplateResponse(
                request=request,
                name="blad.html",
                context={
                    "tytul": "Błąd połączenia z bazą",
                    "komunikat": f"Nie udało się pobrać rekordu o ID {record_id}: {exc}",
                    "powrot_url": _url_listy(wskaznik),
                },
                status_code=503,
            )

        if rekord is None:
            return templates.TemplateResponse(
                request=request,
                name="blad.html",
                context={
                    "tytul": "Nie znaleziono rekordu",
                    "komunikat": f"Rekord o ID {record_id} nie istnieje w bazie danych.",
                    "powrot_url": _url_listy(wskaznik),
                },
                status_code=404,
            )

        powrot_wskaznik = (wskaznik or rekord.get("indicator_name") or "").strip()
        pola = _buduj_pola_formularza(list(rekord.keys()), rekord)
        return templates.TemplateResponse(
            request=request,
            name="edycja.html",
            context={
                "tytul": f"Edycja rekordu (ID: {record_id})",
                "record_id": record_id,
                "pola": pola,
                "bledy": {},
                "blad_bazy": None,
                "powrot_url": _url_listy(powrot_wskaznik),
                "powrot_wskaznik": powrot_wskaznik,
            },
        )

    @aplikacja.post("/rekord/{record_id}", response_class=HTMLResponse)
    async def zapisz_edycje(
        request: Request,
        record_id: int,
        wskaznik: str | None = None,
    ):
        form_data = await request.form()
        dane_formularza = {klucz: str(wartosc) for klucz, wartosc in form_data.items()}
        powrot_wskaznik = (wskaznik or dane_formularza.get("indicator_name") or "").strip()

        try:
            rekord = pobierz_rekord_po_id(record_id)
        except Exception as exc:
            return templates.TemplateResponse(
                request=request,
                name="blad.html",
                context={
                    "tytul": "Błąd połączenia z bazą",
                    "komunikat": f"Nie udało się odczytać rekordu o ID {record_id}: {exc}",
                    "powrot_url": _url_listy(powrot_wskaznik),
                },
                status_code=503,
            )

        if rekord is None:
            return templates.TemplateResponse(
                request=request,
                name="blad.html",
                context={
                    "tytul": "Nie znaleziono rekordu",
                    "komunikat": f"Rekord o ID {record_id} nie istnieje w bazie danych.",
                    "powrot_url": _url_listy(powrot_wskaznik),
                },
                status_code=404,
            )

        kolumny = list(rekord.keys())
        powrot_wskaznik = (powrot_wskaznik or rekord.get("indicator_name") or "").strip()
        zwalidowane, bledy = waliduj_dane_rekordu(dane_formularza, kolumny)

        dane_do_ponownego_wyswietlenia = {**rekord, **dane_formularza}
        for col in kolumny:
            if col.lower() == "id":
                dane_do_ponownego_wyswietlenia[col] = rekord[col]

        if bledy:
            pola = _buduj_pola_formularza(kolumny, dane_do_ponownego_wyswietlenia, bledy)
            return templates.TemplateResponse(
                request=request,
                name="edycja.html",
                context={
                    "tytul": f"Edycja rekordu (ID: {record_id})",
                    "record_id": record_id,
                    "pola": pola,
                    "bledy": bledy,
                    "blad_bazy": None,
                    "powrot_url": _url_listy(powrot_wskaznik),
                    "powrot_wskaznik": powrot_wskaznik,
                },
                status_code=422,
            )

        try:
            zapisz_rekord_w_bazie(record_id, zwalidowane)
        except LookupError:
            return templates.TemplateResponse(
                request=request,
                name="blad.html",
                context={
                    "tytul": "Nie znaleziono rekordu",
                    "komunikat": f"Rekord o ID {record_id} został usunięty przed zapisem.",
                    "powrot_url": _url_listy(powrot_wskaznik),
                },
                status_code=404,
            )
        except Exception as exc:
            pola = _buduj_pola_formularza(kolumny, dane_do_ponownego_wyswietlenia)
            return templates.TemplateResponse(
                request=request,
                name="edycja.html",
                context={
                    "tytul": f"Edycja rekordu (ID: {record_id})",
                    "record_id": record_id,
                    "pola": pola,
                    "bledy": {},
                    "blad_bazy": f"Nie udało się zapisać zmian w bazie: {exc}",
                    "powrot_url": _url_listy(powrot_wskaznik),
                    "powrot_wskaznik": powrot_wskaznik,
                },
                status_code=503,
            )

        docelowy_wskaznik = str(
            zwalidowane.get("indicator_name")
            or rekord.get("indicator_name")
            or powrot_wskaznik
            or ""
        )
        return RedirectResponse(
            url=_url_listy(docelowy_wskaznik, zapisano=record_id),
            status_code=303,
        )

    return aplikacja


app = create_app()
