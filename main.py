import os
from dotenv import load_dotenv
import uvicorn

from web import app


def main():
    load_dotenv()
    host = os.getenv("APP_HOST", "127.0.0.1")
    port = int(os.getenv("APP_PORT", "8000"))
    reload_enabled = os.getenv("APP_RELOAD", "false").strip().lower() in {"1", "true", "yes", "tak"}
    uvicorn.run("main:app", host=host, port=port, reload=reload_enabled)


if __name__ == "__main__":
    main()
