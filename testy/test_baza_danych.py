import os
import unittest
from unittest.mock import MagicMock, patch

from baza_danych import (
    pelna_nazwa_tabeli,
    pobierz_rekord_po_id,
    pobierz_rekordy_wskaznika,
    pobierz_wskazniki,
    zbuduj_connection_string,
)


def _mock_db(description=None, rows=None):
    conn, cur = MagicMock(), MagicMock()
    cur.description = description or []
    cur.fetchall.return_value = rows or []
    conn.cursor.return_value = cur
    return conn, cur


class TestKonfiguracjiIWczytywania(unittest.TestCase):
    @patch("baza_danych.konfiguracja.load_dotenv")
    def test_domyslna_konfiguracja_i_sql_auth(self, _mock_dotenv):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(pelna_nazwa_tabeli(), "[D_UKR].[dbo].[t_tiles]")
            conn_str = zbuduj_connection_string()
            self.assertIn(r"SERVER=localhost\SQLEXPRESS", conn_str)
            self.assertIn("Trusted_Connection=yes", conn_str)

        env = {"DB_DRIVER": "ODBC Driver 18 for SQL Server", "DB_SERVER": "sql.firma", "DB_NAME": "D_UKR_PROD", "DB_TRUSTED_CONNECTION": "no", "DB_USER": "edytor", "DB_PASSWORD": "tajne"}
        with patch.dict(os.environ, env, clear=True):
            conn_str = zbuduj_connection_string()
            self.assertIn("TrustServerCertificate=yes;", conn_str)
            self.assertIn("UID=edytor;PWD=tajne;", conn_str)
            self.assertNotIn("Trusted_Connection", conn_str)

        with patch.dict(os.environ, {"DB_TRUSTED_CONNECTION": "no"}, clear=True):
            with self.assertRaises(ValueError):
                zbuduj_connection_string()

        with patch.dict(os.environ, {"DB_NAME": "D_UKR; DROP TABLE"}, clear=True):
            with self.assertRaises(ValueError):
                zbuduj_connection_string()

    @patch("baza_danych.konfiguracja.pyodbc.connect")
    def test_pobierz_wskazniki_otwiera_i_zamyka_polaczenie(self, mock_connect):
        conn, cur = _mock_db(rows=[("Bezrobocie",), ("Ludność",)])
        mock_connect.return_value = conn

        self.assertEqual(pobierz_wskazniki(), ["Bezrobocie", "Ludność"])
        self.assertIn("SELECT DISTINCT [indicator_name] FROM [D_UKR].[dbo].[t_tiles]", cur.execute.call_args[0][0])
        conn.close.assert_called_once()

    def test_pobierz_rekordy_i_rekord_po_id(self):
        conn, cur = _mock_db([("id",), ("indicator_name",), ("year",)], [(10, "Ludność", 2024)])

        self.assertEqual(pobierz_rekordy_wskaznika("Ludność", conn=conn), [{"id": 10, "indicator_name": "Ludność", "year": 2024}])
        cur.execute.assert_called_with("SELECT * FROM [D_UKR].[dbo].[t_tiles] WHERE [indicator_name] = ? ORDER BY [id]", ["Ludność"])

        self.assertEqual(pobierz_rekord_po_id(10, conn=conn), {"id": 10, "indicator_name": "Ludność", "year": 2024})
        cur.execute.assert_called_with("SELECT * FROM [D_UKR].[dbo].[t_tiles] WHERE [id] = ?", [10])
        conn.close.assert_not_called()

        cur.fetchall.return_value = []
        self.assertIsNone(pobierz_rekord_po_id(999, conn=conn))
