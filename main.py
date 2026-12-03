import os
from dotenv import load_dotenv
import uvicorn
from web import app

if __name__ == "__main__":
    load_dotenv()
    uvicorn.run("main:app", host=os.getenv("APP_HOST", "127.0.0.1"), port=int(os.getenv("APP_PORT", "8000")))
