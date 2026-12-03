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
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app = FastAPI(title="Edytor Bazy D_UKR")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


def _url_listy(wskaznik: str | None = None, zapisano: int | None = None) -> str:
    params = {k: v for k, v in (("wskaznik", wskaznik), ("zapisano", zapisano)) if v not in (None, "")}
    return f"/?{urlencode(params)}" if params else "/"


def _buduj_pola(kolumny: list[str], wartosci: dict[str, Any], bledy: dict[str, str]) -> list[dict[str, Any]]:
    pola = []
    for col in kolumny:
        val = wartosci.get(col)
        tekst = "" if val is None or (isinstance(val, float) and math.isnan(val)) else str(val)
        pola.append(
            {
                "nazwa": col,
                "wartosc": tekst,
                "tylko_odczyt": col.lower() == "id",
                "wieloliniowe": col.lower().startswith(("description", "info", "opis")) or len(tekst) > 80 or "\n" in tekst,
                "wskazowka": opis_typu_pola(col),
                "blad": bledy.get(col),
            }
        )
    return pola


def _render_blad(request: Request, tytul: str, komunikat: str, powrot_url: str, status_code: int):
    return templates.TemplateResponse(
        request,
        "blad.html",
        {"tytul": tytul, "komunikat": komunikat, "powrot_url": powrot_url},
        status_code=status_code,
    )


def _render_edycja(
    request: Request,
    record_id: int,
    kolumny: list[str],
    wartosci: dict[str, Any],
    powrot_wskaznik: str,
    bledy: dict[str, str] | None = None,
    blad_bazy: str | None = None,
    status_code: int = 200,
):
    bledy = bledy or {}
    return templates.TemplateResponse(
        request,
        "edycja.html",
        {
            "tytul": f"Edycja rekordu (ID: {record_id})",
            "record_id": record_id,
            "pola": _buduj_pola(kolumny, wartosci, bledy),
            "bledy": bledy,
            "blad_bazy": blad_bazy,
            "powrot_url": _url_listy(powrot_wskaznik),
            "powrot_wskaznik": powrot_wskaznik,
        },
        status_code=status_code,
    )


def _zaladuj_rekord(request: Request, record_id: int, powrot_wskaznik: str):
    try:
        rekord = pobierz_rekord_po_id(record_id)
    except Exception as exc:
        return None, _render_blad(
            request,
            "Błąd połączenia z bazą",
            f"Nie udało się pobrać rekordu o ID {record_id}: {exc}",
            _url_listy(powrot_wskaznik),
            503,
        )
    if rekord is None:
        return None, _render_blad(
            request,
            "Nie znaleziono rekordu",
            f"Rekord o ID {record_id} nie istnieje w bazie danych.",
            _url_listy(powrot_wskaznik),
            404,
        )
    return rekord, None


@app.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def strona_glowna(request: Request, wskaznik: str | None = None, zapisano: int | None = None):
    wybrany = (wskaznik or "").strip()
    wskazniki, rekordy, blad_bazy, status_code = [], [], None, 200
    try:
        wskazniki = pobierz_wskazniki()
        if wybrany:
            rekordy = pobierz_rekordy_wskaznika(wybrany)
    except Exception as exc:
        blad_bazy, status_code = str(exc), 503

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "tytul": "Zarządzanie Bazą D_UKR",
            "wskazniki": wskazniki,
            "wybrany_wskaznik": wybrany,
            "rekordy": rekordy,
            "zapisano": zapisano,
            "blad_bazy": blad_bazy,
        },
        status_code=status_code,
    )


@app.get("/rekord/{record_id}", response_class=HTMLResponse)
def formularz_edycji(request: Request, record_id: int, wskaznik: str | None = None):
    rekord, blad_resp = _zaladuj_rekord(request, record_id, (wskaznik or "").strip())
    if blad_resp:
        return blad_resp
    powrot_wskaznik = (wskaznik or rekord.get("indicator_name") or "").strip()
    return _render_edycja(request, record_id, list(rekord.keys()), rekord, powrot_wskaznik)


@app.post("/rekord/{record_id}", response_class=HTMLResponse)
async def zapisz_edycje(request: Request, record_id: int, wskaznik: str | None = None):
    form_data = {k: str(v) for k, v in (await request.form()).items()}
    powrot_wskaznik = (wskaznik or form_data.get("indicator_name") or "").strip()

    rekord, blad_resp = _zaladuj_rekord(request, record_id, powrot_wskaznik)
    if blad_resp:
        return blad_resp

    kolumny = list(rekord.keys())
    powrot_wskaznik = (powrot_wskaznik or rekord.get("indicator_name") or "").strip()
    zwalidowane, bledy = waliduj_dane_rekordu(form_data, kolumny)
    dane_formularza = {**rekord, **form_data, **{c: rekord[c] for c in kolumny if c.lower() == "id"}}

    if bledy:
        return _render_edycja(request, record_id, kolumny, dane_formularza, powrot_wskaznik, bledy=bledy, status_code=422)

    try:
        zapisz_rekord_w_bazie(record_id, zwalidowane)
    except LookupError:
        return _render_blad(
            request,
            "Nie znaleziono rekordu",
            f"Rekord o ID {record_id} został usunięty przed zapisem.",
            _url_listy(powrot_wskaznik),
            404,
        )
    except Exception as exc:
        return _render_edycja(
            request,
            record_id,
            kolumny,
            dane_formularza,
            powrot_wskaznik,
            blad_bazy=f"Nie udało się zapisać zmian w bazie: {exc}",
            status_code=503,
        )

    docelowy = str(zwalidowane.get("indicator_name") or rekord.get("indicator_name") or powrot_wskaznik or "")
    return RedirectResponse(url=_url_listy(docelowy, zapisano=record_id), status_code=303)
