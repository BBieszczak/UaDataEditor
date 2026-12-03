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
from edycja import waliduj_dane_rekordu

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app = FastAPI(title="Edytor Bazy D_UKR")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


def _url_listy(wskaznik: str | None = None, zapisano: int | None = None) -> str:
    params = {k: v for k, v in (("wskaznik", wskaznik), ("zapisano", zapisano)) if v not in (None, "")}
    return f"/?{urlencode(params)}" if params else "/"


def _render_index(
    request: Request,
    wskaznik: str | None = None,
    zapisano: int | None = None,
    blad: str | None = None,
    status_code: int = 200,
):
    wybrany = (wskaznik or "").strip()
    wskazniki, rekordy = [], []
    if blad is None:
        try:
            wskazniki = pobierz_wskazniki()
            if wybrany:
                rekordy = pobierz_rekordy_wskaznika(wybrany)
        except Exception as exc:
            blad, status_code = str(exc), 503

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "tytul": "Zarządzanie Bazą D_UKR",
            "wskazniki": wskazniki,
            "wybrany_wskaznik": wybrany,
            "rekordy": rekordy,
            "zapisano": zapisano,
            "blad_bazy": blad,
        },
        status_code=status_code,
    )


def _render_edycja(
    request: Request,
    record_id: int,
    wartosci: dict[str, Any],
    powrot_wskaznik: str,
    bledy: dict[str, str] | None = None,
    blad_bazy: str | None = None,
    status_code: int = 200,
):
    return templates.TemplateResponse(
        request,
        "edycja.html",
        {
            "tytul": f"Edycja rekordu (ID: {record_id})",
            "record_id": record_id,
            "wartosci": wartosci,
            "bledy": bledy or {},
            "blad_bazy": blad_bazy,
            "powrot_url": _url_listy(powrot_wskaznik),
            "powrot_wskaznik": powrot_wskaznik,
        },
        status_code=status_code,
    )


def _pobierz_rekord_lub_blad(request: Request, record_id: int, wskaznik: str):
    try:
        rekord = pobierz_rekord_po_id(record_id)
    except Exception as exc:
        return None, _render_index(request, wskaznik, blad=f"Nie udało się pobrać rekordu o ID {record_id}: {exc}", status_code=503)
    if rekord is None:
        return None, _render_index(request, wskaznik, blad=f"Rekord o ID {record_id} nie istnieje w bazie danych.", status_code=404)
    return rekord, None


@app.get("/", response_class=HTMLResponse)
def strona_glowna(request: Request, wskaznik: str | None = None, zapisano: int | None = None):
    return _render_index(request, wskaznik, zapisano=zapisano)


@app.get("/rekord/{record_id}", response_class=HTMLResponse)
def formularz_edycji(request: Request, record_id: int, wskaznik: str | None = None):
    rekord, blad_resp = _pobierz_rekord_lub_blad(request, record_id, (wskaznik or "").strip())
    if blad_resp:
        return blad_resp
    powrot = (wskaznik or rekord.get("indicator_name") or "").strip()
    return _render_edycja(request, record_id, rekord, powrot)


@app.post("/rekord/{record_id}", response_class=HTMLResponse)
async def zapisz_edycje(request: Request, record_id: int, wskaznik: str | None = None):
    form_data = {k: str(v) for k, v in (await request.form()).items()}
    powrot = (wskaznik or form_data.get("indicator_name") or "").strip()

    rekord, blad_resp = _pobierz_rekord_lub_blad(request, record_id, powrot)
    if blad_resp:
        return blad_resp

    powrot = (powrot or rekord.get("indicator_name") or "").strip()
    zwalidowane, bledy = waliduj_dane_rekordu(form_data, rekord.keys())
    wartosci = {**rekord, **form_data, **{c: rekord[c] for c in rekord if c.lower() == "id"}}

    if bledy:
        return _render_edycja(request, record_id, wartosci, powrot, bledy=bledy, status_code=422)

    try:
        zapisz_rekord_w_bazie(record_id, zwalidowane)
    except LookupError:
        return _render_index(request, powrot, blad=f"Rekord o ID {record_id} został usunięty przed zapisem.", status_code=404)
    except Exception as exc:
        return _render_edycja(request, record_id, wartosci, powrot, blad_bazy=f"Nie udało się zapisać zmian w bazie: {exc}", status_code=503)

    docelowy = str(zwalidowane.get("indicator_name") or rekord.get("indicator_name") or powrot)
    return RedirectResponse(url=_url_listy(docelowy, zapisano=record_id), status_code=303)
