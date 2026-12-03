import unittest
from unittest.mock import MagicMock, patch

from baza_danych import zapisz_rekord_w_bazie


def _mock_connect(mock_connect, rowcount=1):
    conn, cur = MagicMock(), MagicMock()
    cur.rowcount = rowcount
    conn.cursor.return_value = cur
    mock_connect.return_value = conn
    return conn, cur


class TestZapisuDoBazy(unittest.TestCase):
    @patch("baza_danych.konfiguracja.pyodbc.connect")
    def test_zapisz_rekord_buduje_update_i_pomija_id(self, mock_connect):
        conn, cur = _mock_connect(mock_connect)

        wynik = zapisz_rekord_w_bazie(99, {"id": 99, "indicator_name": "Test", "year": 2024, "value_change_percent": 15.5})

        self.assertEqual(wynik, 1)
        sql, wartosci = cur.execute.call_args[0]
        self.assertEqual(sql, "UPDATE [D_UKR].[dbo].[t_tiles] SET [indicator_name] = ?, [year] = ?, [value_change_percent] = ? WHERE [id] = ?")
        self.assertEqual(wartosci, ["Test", 2024, 15.5, 99])
        conn.commit.assert_called_once()
        conn.close.assert_called_once()

    @patch("baza_danych.konfiguracja.pyodbc.connect")
    def test_zapisz_rekord_mapuje_nan_i_none(self, mock_connect):
        _conn, cur = _mock_connect(mock_connect)

        zapisz_rekord_w_bazie(42, {"description_pl": "Opis", "year": None, "value_share_percent": float("nan")})

        _sql, wartosci = cur.execute.call_args[0]
        self.assertEqual(wartosci, ["Opis", None, None, 42])

    @patch("baza_danych.konfiguracja.pyodbc.connect")
    def test_zapisz_rekord_nieistniejace_id_i_blad_sql(self, mock_connect):
        conn, _cur = _mock_connect(mock_connect, rowcount=0)
        with self.assertRaises(LookupError):
            zapisz_rekord_w_bazie(9999, {"description_pl": "Test"})
        conn.commit.assert_not_called()
        conn.rollback.assert_called_once()

        conn_err, cur_err = _mock_connect(mock_connect)
        cur_err.execute.side_effect = RuntimeError("Błąd SQL")
        with self.assertRaises(RuntimeError):
            zapisz_rekord_w_bazie(10, {"description_pl": "Test"})
        conn_err.rollback.assert_called_once()
        conn_err.close.assert_called_once()

    def test_zapisz_rekord_blokuje_puste_kolumny_i_niebezpieczne_nazwy(self):
        for dane in ({"id": 10}, {"year]; DROP TABLE t_tiles;--": 2024}):
            with self.subTest(dane=dane), self.assertRaises(ValueError):
                zapisz_rekord_w_bazie(10, dane)
