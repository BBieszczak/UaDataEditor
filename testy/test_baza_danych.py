import os
import unittest
from unittest.mock import MagicMock, patch

from baza_danych import (
    otworz_polaczenie,
    pobierz_konfiguracje_bazy,
    pobierz_rekord_po_id,
    pobierz_rekordy_wskaznika,
    pobierz_wskazniki,
    zbuduj_connection_string,
)


class TestKonfiguracjiIWczytywania(unittest.TestCase):
    @patch("baza_danych.konfiguracja.load_dotenv")
    def test_domyslna_konfiguracja_i_connection_string(self, _mock_dotenv):
        with patch.dict(os.environ, {}, clear=True):
            konfig = pobierz_konfiguracje_bazy()
            conn_str = zbuduj_connection_string(konfig)

        self.assertEqual(konfig.server, r"localhost\SQLEXPRESS")
        self.assertEqual(konfig.database, "D_UKR")
        self.assertEqual(konfig.schema, "dbo")
        self.assertEqual(konfig.table, "t_tiles")
        self.assertTrue(konfig.trusted_connection)
        self.assertIn("DRIVER={ODBC Driver 17 for SQL Server}", conn_str)
        self.assertIn(r"SERVER=localhost\SQLEXPRESS", conn_str)
        self.assertIn("DATABASE=D_UKR", conn_str)
        self.assertIn("Trusted_Connection=yes", conn_str)

    @patch("baza_danych.konfiguracja.load_dotenv")
    def test_konfiguracja_sql_auth_i_walidacja_identyfikatorow(self, _mock_dotenv):
        env = {
            "DB_SERVER": "sql.firma.local",
            "DB_NAME": "D_UKR_PROD",
            "DB_TRUSTED_CONNECTION": "no",
            "DB_USER": "edytor",
            "DB_PASSWORD": "tajne",
        }
        with patch.dict(os.environ, env, clear=True):
            conn_str = zbuduj_connection_string()

        self.assertIn("SERVER=sql.firma.local", conn_str)
        self.assertIn("DATABASE=D_UKR_PROD", conn_str)
        self.assertIn("UID=edytor", conn_str)
        self.assertIn("PWD=tajne", conn_str)
        self.assertNotIn("Trusted_Connection", conn_str)

        with patch.dict(os.environ, {"DB_TRUSTED_CONNECTION": "no"}, clear=True):
            with self.assertRaises(ValueError):
                zbuduj_connection_string()

        with patch.dict(os.environ, {"DB_NAME": "D_UKR; DROP TABLE"}, clear=True):
            with self.assertRaises(ValueError):
                pobierz_konfiguracje_bazy()

    @patch("baza_danych.konfiguracja.pyodbc", None)
    def test_otworz_polaczenie_bez_pyodbc_zglasza_czytelny_blad(self):
        with self.assertRaises(ModuleNotFoundError):
            otworz_polaczenie()

    @patch("baza_danych.konfiguracja.pyodbc")
    def test_pobierz_wskazniki_otwiera_i_zamyka_polaczenie(self, mock_pyodbc):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = [("Bezrobocie",), ("Ludność",)]
        mock_pyodbc.connect.return_value = mock_conn
        mock_conn.cursor.return_value = mock_cursor

        wynik = pobierz_wskazniki()

        self.assertEqual(wynik, ["Bezrobocie", "Ludność"])
        zapytanie_sql = mock_cursor.execute.call_args[0][0]
        self.assertIn("SELECT DISTINCT [indicator_name] FROM [D_UKR].[dbo].[t_tiles]", zapytanie_sql)
        mock_conn.close.assert_called_once()

    def test_pobierz_rekordy_i_pojedynczy_rekord_po_id(self):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.description = [("id",), ("indicator_name",), ("year",)]
        mock_cursor.fetchall.return_value = [(10, "Ludność", 2024)]
        mock_conn.cursor.return_value = mock_cursor

        rekordy = pobierz_rekordy_wskaznika("Ludność", conn=mock_conn)
        self.assertEqual(rekordy, [{"id": 10, "indicator_name": "Ludność", "year": 2024}])
        mock_cursor.execute.assert_called_with(
            "SELECT * FROM [D_UKR].[dbo].[t_tiles] WHERE [indicator_name] = ? ORDER BY [id]",
            ["Ludność"],
        )
        mock_conn.close.assert_not_called()

        rekord = pobierz_rekord_po_id(10, conn=mock_conn)
        self.assertEqual(rekord, {"id": 10, "indicator_name": "Ludność", "year": 2024})
        mock_cursor.execute.assert_called_with(
            "SELECT * FROM [D_UKR].[dbo].[t_tiles] WHERE [id] = ?",
            [10],
        )

        mock_cursor.fetchall.return_value = []
        self.assertIsNone(pobierz_rekord_po_id(999, conn=mock_conn))


if __name__ == "__main__":
    unittest.main()
