import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from web import app

REKORD = {
    "id": 10,
    "indicator_name": "Ludność",
    "year": 2024,
    "order": 1,
    "value_change_percent": 12.5,
    "description_pl": "Liczba osób z Ukrainy",
}


class TestAplikacjiWebowej(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_pliki_statyczne(self):
        resp = self.client.get("/static/styles.css")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/css", resp.headers["content-type"])

    @patch("web.app.pobierz_rekordy_wskaznika")
    @patch("web.app.pobierz_wskazniki")
    def test_strona_glowna(self, mock_wskazniki, mock_rekordy):
        mock_wskazniki.return_value = ["Bezrobocie", "Ludność"]
        mock_rekordy.return_value = [REKORD]

        resp_pusta = self.client.get("/")
        self.assertEqual(resp_pusta.status_code, 200)
        self.assertIn("Ludność", resp_pusta.text)
        mock_rekordy.assert_not_called()

        resp_lista = self.client.get("/?wskaznik=Ludno%C5%9B%C4%87")
        self.assertEqual(resp_lista.status_code, 200)
        mock_rekordy.assert_called_once_with("Ludność")
        self.assertIn("/rekord/10", resp_lista.text)

    @patch("web.app.pobierz_wskazniki", side_effect=RuntimeError("Brak SQL"))
    def test_strona_glowna_blad_bazy(self, _mock_wskazniki):
        resp = self.client.get("/?wskaznik=Ludno%C5%9B%C4%87")
        self.assertEqual(resp.status_code, 503)
        self.assertIn("Brak SQL", resp.text)
        self.assertIn("Powrót do listy wskaźników", resp.text)
        self.assertNotIn("Brak rekordów dla wybranego wskaźnika", resp.text)

    @patch("web.app.pobierz_rekord_po_id")
    def test_formularz_edycji_get(self, mock_pobierz):
        mock_pobierz.return_value = REKORD
        resp = self.client.get("/rekord/10")
        self.assertEqual(resp.status_code, 200)
        self.assertIn('name="id"', resp.text)
        self.assertIn("readonly", resp.text)
        self.assertIn("<textarea", resp.text)

        mock_pobierz.return_value = None
        resp_404 = self.client.get("/rekord/999?wskaznik=Test")
        self.assertEqual(resp_404.status_code, 404)
        self.assertIn("Nie znaleziono rekordu", resp_404.text)
        self.assertIn("Rekord o ID 999 nie istnieje", resp_404.text)
        self.assertNotIn("Błąd połączenia z bazą danych", resp_404.text)
        self.assertNotIn("Brak rekordów dla wybranego wskaźnika", resp_404.text)

    @patch("web.app.zapisz_rekord_w_bazie")
    @patch("web.app.pobierz_rekord_po_id", return_value=REKORD)
    def test_zapis_edycji_sukces_422_i_503(self, _mock_pobierz, mock_zapisz):
        resp_ok = self.client.post(
            "/rekord/10",
            data={"id": "999", "indicator_name": "Ludność", "year": "2025", "order": "", "value_change_percent": "-5,2%", "description_pl": "Nowy"},
            follow_redirects=False,
        )
        self.assertEqual(resp_ok.status_code, 303)
        self.assertIn("zapisano=10", resp_ok.headers["location"])
        mock_zapisz.assert_called_once_with(10, {"indicator_name": "Ludność", "year": 2025, "order": None, "value_change_percent": -5.2, "description_pl": "Nowy"})

        mock_zapisz.reset_mock()
        resp_422 = self.client.post(
            "/rekord/10",
            data={"indicator_name": "Ludność", "year": "zle", "order": "1", "value_change_percent": "abc", "description_pl": "Zachowany tekst"},
        )
        self.assertEqual(resp_422.status_code, 422)
        mock_zapisz.assert_not_called()
        self.assertIn("Zachowany tekst", resp_422.text)

        mock_zapisz.side_effect = RuntimeError("Timeout SQL")
        resp_503 = self.client.post(
            "/rekord/10",
            data={"indicator_name": "Ludność", "year": "2025", "order": "1", "value_change_percent": "10", "description_pl": "Opis"},
        )
        self.assertEqual(resp_503.status_code, 503)
        self.assertIn("Timeout SQL", resp_503.text)
