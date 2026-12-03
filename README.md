# UaDataEditor

Aplikacja webowa w języku Python (FastAPI) do przeglądania i edycji danych kafelkowych w bazie MS SQL (`D_UKR`).

## Struktura projektu

```text
├── baza_danych/          # Konfiguracja połączenia, odczyt i zapis w MS SQL
├── edycja/               # Walidacja pól formularza
├── web/                  # Aplikacja FastAPI, szablony HTML i style CSS
├── testy/                # Testy jednostkowe
├── .env.example          # Przykładowa konfiguracja bazy i serwera
├── main.py               # Punkt startowy serwera WWW
└── requirements.txt
```

## Uruchomienie

Wymagania: **Python 3.10+**, uruchomiony **MS SQL Server** oraz sterownik **ODBC Driver 17 for SQL Server**.

```powershell
# 1. Środowisko wirtualne i zależności
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Konfiguracja (uzupełnij dane bazy w .env, jeśli różnią się od domyślnych)
copy .env.example .env

# 3. Start aplikacji
.\.venv\Scripts\python.exe main.py
```

Po uruchomieniu otwórz w przeglądarce `http://127.0.0.1:8000`.

## Testy

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s testy -v
```
