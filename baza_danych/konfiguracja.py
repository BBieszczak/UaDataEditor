from contextlib import contextmanager
import os
from pathlib import Path
from dotenv import load_dotenv
import pyodbc

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


def _nazwa_bazy() -> str:
    load_dotenv(ENV_PATH)
    db = (os.getenv("DB_NAME") or "D_UKR").strip()
    if not db or not db.replace("_", "").isalnum():
        raise ValueError(f"Nieprawidłowa nazwa bazy DB_NAME: '{db}'")
    return db


def pelna_nazwa_tabeli() -> str:
    """Zwraca nazwę tabeli [DB_NAME].[dbo].[t_tiles]."""
    return f"[{_nazwa_bazy()}].[dbo].[t_tiles]"


def zbuduj_connection_string() -> str:
    """Buduje connection string ODBC na podstawie .env i zmiennych środowiskowych."""
    database = _nazwa_bazy()
    driver = (os.getenv("DB_DRIVER") or "ODBC Driver 17 for SQL Server").strip()
    server = (os.getenv("DB_SERVER") or r"localhost\SQLEXPRESS").strip()
    trusted = (os.getenv("DB_TRUSTED_CONNECTION") or "yes").strip().lower() in {"1", "true", "yes", "tak", "on"}

    czesci = [f"DRIVER={{{driver}}}", f"SERVER={server}", f"DATABASE={database}"]
    if "18" in driver:
        czesci.append("TrustServerCertificate=yes")
    if trusted:
        czesci.append("Trusted_Connection=yes")
    else:
        user, password = os.getenv("DB_USER", "").strip(), os.getenv("DB_PASSWORD", "")
        if not user or not password:
            raise ValueError("Przy DB_TRUSTED_CONNECTION=no wymagane są DB_USER i DB_PASSWORD.")
        czesci.extend([f"UID={user}", f"PWD={password}"])
    return ";".join(czesci) + ";"


@contextmanager
def polaczenie(conn=None):
    """Context manager dla połączenia pyodbc (rollback przy błędzie, zamknięcie na końcu)."""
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
