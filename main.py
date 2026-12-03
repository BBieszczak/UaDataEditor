import os
import uvicorn

from baza_danych.konfiguracja import load_dotenv
from web import app


def main():
    load_dotenv()
    host = os.getenv("APP_HOST", "127.0.0.1")
    port = int(os.getenv("APP_PORT", "8000"))
    reload_enabled = os.getenv("APP_RELOAD", "false").strip().lower() in {"1", "true", "yes", "tak"}

    print(f"Uruchamianie serwera WWW pod adresem http://{host}:{port} ...")
    uvicorn.run("web.app:app", host=host, port=port, reload=reload_enabled)


if __name__ == "__main__":
    main()
