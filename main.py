import os
from pathlib import Path
from dotenv import load_dotenv
import uvicorn
from web import app

if __name__ == "__main__":
    load_dotenv(Path(__file__).resolve().parent / ".env")
    uvicorn.run(app, host=os.getenv("APP_HOST") or "127.0.0.1", port=int(os.getenv("APP_PORT") or "8000"))
