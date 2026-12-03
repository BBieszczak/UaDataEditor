from contextlib import contextmanager
import os
import re
from dotenv import load_dotenv
import pyodbc

_IDENT_RE = re.compile(r"^[A-Za-z0-9_]+$")


def _sql_ident(env_key: str, default: str) -> str:
    """Pobiera identyfikator SQL ze środowiska i weryfikuje bezpieczne znaki."""
    wartosc = (os.getenv(env_key) or default).strip()
    if not _IDENT_RE.match(wartosc):
        raise ValueError(f"Nieprawidłowy identyfikator SQL dla '{env_key}': '{wartosc}'")
    return wartosc


def pelna_nazwa_tabeli() -> str:
    """Zwraca nazwę tabeli w formacie [baza].[schemat].[tabela]."""
    load_dotenv()
    return f"[{_sql_ident('DB_NAME', 'D_UKR')}].[{_sql_ident('DB_SCHEMA', 'dbo')}].[{_sql_ident('DB_TABLE', 't_tiles')}]"


def zbuduj_connection_string() -> str:
    """Buduje connection string ODBC na podstawie .env i zmiennych środowiskowych."""
    load_dotenv()
    driver = (os.getenv("DB_DRIVER") or "ODBC Driver 17 for SQL Server").strip()
    server = (os.getenv("DB_SERVER") or r"localhost\SQLEXPRESS").strip()
    database = _sql_ident("DB_NAME", "D_UKR")
    trusted = (os.getenv("DB_TRUSTED_CONNECTION") or "yes").strip().lower() in {"1", "true", "yes", "tak", "on"}

    czesci = [f"DRIVER={{{driver}}}", f"SERVER={server}", f"DATABASE={database}"]
    if trusted:
        czesci.append("Trusted_Connection=yes")
    else:
        user = os.getenv("DB_USER", "").strip()
        password = os.getenv("DB_PASSWORD", "")
        if not user or not password:
            raise ValueError("Przy DB_TRUSTED_CONNECTION=no wymagane są DB_USER i DB_PASSWORD.")
        czesci.extend([f"UID={user}", f"PWD={password}"])

    return ";".join(czesci) + ";"


@contextmanager
def polaczenie(conn=None):
    """Udostępnia połączenie pyodbc i automatycznie zarządza rollbackiem oraz zamknięciem."""
    db = conn if conn is not None else pyodbc.connect(zbuduj_connection_string())
    try:
        yield db
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass
        raise
    finally:
        if conn is None:
            db.close()
