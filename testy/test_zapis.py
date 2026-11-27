import unittest
from unittest.mock import MagicMock, patch
import pandas as pd

from baza_danych import zapisz_rekord_w_bazie, zapisz_zmiany_w_bazie


class TestZapisuDoBazy(unittest.TestCase):
    @patch("baza_danych.konfiguracja.pyodbc")
    def test_zapisz_zmiany_w_bazie_adapter_dataframe(self, mock_pyodbc):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.rowcount = 1
        mock_pyodbc.connect.return_value = mock_conn
        mock_conn.cursor.return_value = mock_cursor

        df = pd.DataFrame(
            {
                "id": [99],
                "indicator_name": ["Wskaźnik testowy"],
                "year": [2024],
                "value_change_percent": [15.5],
            }
        )

        zapisz_zmiany_w_bazie(df, row_idx=0)

        mock_pyodbc.connect.assert_called_once()
        mock_cursor.execute.assert_called_once()
        mock_conn.commit.assert_called_once()
        mock_conn.close.assert_called_once()

        zapytanie_sql, wartosci = mock_cursor.execute.call_args[0]
        self.assertIn("UPDATE [D_UKR].[dbo].[t_tiles] SET", zapytanie_sql)
        self.assertIn("[indicator_name] = ?", zapytanie_sql)
        self.assertIn("[year] = ?", zapytanie_sql)
        czesc_set = zapytanie_sql.split("WHERE")[0]
        self.assertNotIn("[id] = ?", czesc_set)
        self.assertTrue(zapytanie_sql.endswith("WHERE [id] = ?"))

        self.assertEqual(wartosci, ["Wskaźnik testowy", 2024, 15.5, 99])

    @patch("baza_danych.konfiguracja.pyodbc")
    def test_zapisz_rekord_w_bazie_mapuje_nan_i_none(self, mock_pyodbc):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.rowcount = 1
        mock_pyodbc.connect.return_value = mock_conn
        mock_conn.cursor.return_value = mock_cursor

        wynik = zapisz_rekord_w_bazie(
            42,
            {
                "id": 999,
                "description_pl": "Opis",
                "year": None,
                "value_share_percent": float("nan"),
            },
        )

        self.assertEqual(wynik, 1)
        zapytanie_sql, wartosci = mock_cursor.execute.call_args[0]
        self.assertEqual(
            zapytanie_sql,
            "UPDATE [D_UKR].[dbo].[t_tiles] SET [description_pl] = ?, [year] = ?, [value_share_percent] = ? WHERE [id] = ?",
        )
        self.assertEqual(wartosci, ["Opis", None, None, 42])
        mock_conn.commit.assert_called_once()
        mock_conn.close.assert_called_once()

    @patch("baza_danych.konfiguracja.pyodbc")
    def test_zapisz_rekord_w_bazie_nieistniejace_id_rzuca_blad(self, mock_pyodbc):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.rowcount = 0
        mock_pyodbc.connect.return_value = mock_conn
        mock_conn.cursor.return_value = mock_cursor

        with self.assertRaises(LookupError):
            zapisz_rekord_w_bazie(9999, {"description_pl": "Test"})

        mock_conn.commit.assert_not_called()
        mock_conn.rollback.assert_called()
        mock_conn.close.assert_called_once()

    @patch("baza_danych.konfiguracja.pyodbc")
    def test_zapisz_rekord_w_bazie_propaguje_blad_sql(self, mock_pyodbc):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.execute.side_effect = RuntimeError("Błąd zapisu SQL")
        mock_pyodbc.connect.return_value = mock_conn
        mock_conn.cursor.return_value = mock_cursor

        with self.assertRaises(RuntimeError):
            zapisz_rekord_w_bazie(10, {"description_pl": "Test"})

        mock_conn.commit.assert_not_called()
        mock_conn.rollback.assert_called_once()
        mock_conn.close.assert_called_once()

    def test_zapisz_rekord_w_bazie_blokuje_puste_kolumny_i_niebezpieczne_nazwy(self):
        with self.assertRaises(ValueError):
            zapisz_rekord_w_bazie(10, {"id": 10})

        with self.assertRaises(ValueError):
            zapisz_rekord_w_bazie(10, {"year]; DROP TABLE t_tiles;--": 2024})


if __name__ == "__main__":
    unittest.main()
