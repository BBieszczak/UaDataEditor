# UaDataEditor

Aplikacja desktopowa w języku Python przeznaczona do wczytywania, zarządzania oraz edycji danych kafelkowych zapisywanych w lokalnej bazie danych.

---

## 📁 Struktura projektu

```text
├── baza_danych/
│   ├── __init__.py
│   ├── wczytywanie.py    # Moduł odpowiedzialny za pobieranie i parsowanie danych
│   └── zapis.py          # Moduł odpowiedzialny za utrwalanie zmian w bazie
├── build/                # Pliki tymczasowe procesu budowania (PyInstaller)
├── dist/                 # Skompilowana aplikacja (.exe)
├── Edytor_D_UKR.spec     # Konfiguracja budowania pliku wykonywalnego PyInstaller
└── README.md
