from dataclasses import dataclass
import os
from pathlib import Path
import re

try:
    import pyodbc
except ImportError:
    pyodbc = None

try:
    from dotenv import load_dotenv as _dotenv_load
except ImportError:
    _dotenv_load = None

_IDENTYFIKATOR_RE = re.compile(r"^[A-Za-z0-9_]+$")


def load_dotenv(sciezka: str = ".env") -> bool:
    """Wczytuje zmienne z pliku .env bez nadpisywania istniejących zmiennych środowiskowych."""
    if _dotenv_load is not None:
        return bool(_dotenv_load(sciezka))

    env_path = Path(sciezka)
    if not env_path.is_file():
        return False

    for surowa_linia in env_path.read_text(encoding="utf-8").splitlines():
        linia = surowa_linia.strip()
        if not linia or linia.startswith("#") or "=" not in linia:
            continue
        klucz, wartosc = linia.split("=", 1)
        klucz = klucz.strip()
        wartosc = wartosc.strip().strip('"').strip("'")
        if klucz and klucz not in os.environ:
            os.environ[klucz] = wartosc
    return True


def _czytaj_bool(wartosc: str | None, domyslna: bool = True) -> bool:
    """Konwertuje tekstową flagę środowiskową na wartość logiczną."""
    if wartosc is None or wartosc.strip() == "":
        return domyslna
    return wartosc.strip().lower() in {"1", "true", "yes", "tak", "on"}


def _waliduj_identyfikator_sql(nazwa: str, pole: str) -> str:
    """Sprawdza, czy nazwa bazy, schematu lub tabeli zawiera tylko bezpieczne znaki."""
    czysta = nazwa.strip()
    if not _IDENTYFIKATOR_RE.match(czysta):
        raise ValueError(f"Nieprawidłowy identyfikator SQL dla '{pole}': '{nazwa}'")
    return czysta


@dataclass(frozen=True)
class KonfiguracjaBazy:
    """Parametry połączenia z bazą danych MS SQL Server."""

    driver: str
    server: str
    database: str
    schema: str
    table: str
    trusted_connection: bool
    user: str = ""
    password: str = ""


def pobierz_konfiguracje_bazy() -> KonfiguracjaBazy:
    """Wczytuje konfigurację bazy z pliku .env oraz zmiennych środowiskowych."""
    load_dotenv()
    return KonfiguracjaBazy(
        driver=(os.getenv("DB_DRIVER") or "ODBC Driver 17 for SQL Server").strip(),
        server=(os.getenv("DB_SERVER") or r"localhost\SQLEXPRESS").strip(),
        database=_waliduj_identyfikator_sql(os.getenv("DB_NAME") or "D_UKR", "DB_NAME"),
        schema=_waliduj_identyfikator_sql(os.getenv("DB_SCHEMA") or "dbo", "DB_SCHEMA"),
        table=_waliduj_identyfikator_sql(os.getenv("DB_TABLE") or "t_tiles", "DB_TABLE"),
        trusted_connection=_czytaj_bool(os.getenv("DB_TRUSTED_CONNECTION"), domyslna=True),
        user=os.getenv("DB_USER", "").strip(),
        password=os.getenv("DB_PASSWORD", ""),
    )


def pelna_nazwa_tabeli(konfig: KonfiguracjaBazy | None = None) -> str:
    """Zwraca pełną nazwę tabeli docelowej w formacie [baza].[schemat].[tabela]."""
    cfg = konfig or pobierz_konfiguracje_bazy()
    return f"[{cfg.database}].[{cfg.schema}].[{cfg.table}]"


def zbuduj_connection_string(konfig: KonfiguracjaBazy | None = None) -> str:
    """Buduje connection string ODBC na podstawie konfiguracji bazy."""
    cfg = konfig or pobierz_konfiguracje_bazy()
    if not cfg.driver or not cfg.server:
        raise ValueError("Wymagane są parametry DB_DRIVER oraz DB_SERVER.")

    czesci = [
        f"DRIVER={{{cfg.driver}}}",
        f"SERVER={cfg.server}",
        f"DATABASE={cfg.database}",
    ]

    if cfg.trusted_connection:
        czesci.append("Trusted_Connection=yes")
    else:
        if not cfg.user or not cfg.password:
            raise ValueError(
                "Przy DB_TRUSTED_CONNECTION=no wymagane są parametry DB_USER oraz DB_PASSWORD."
            )
        czesci.append(f"UID={cfg.user}")
        czesci.append(f"PWD={cfg.password}")

    return ";".join(czesci) + ";"


def otworz_polaczenie(konfig: KonfiguracjaBazy | None = None):
    """Otwiera i zwraca nowe połączenie pyodbc do bazy danych."""
    if pyodbc is None:
        raise ModuleNotFoundError(
            "Brak biblioteki 'pyodbc'. Zainstaluj zależności poleceniem: pip install -r requirements.txt"
        )
    conn_str = zbuduj_connection_string(konfig)
    return pyodbc.connect(conn_str)
