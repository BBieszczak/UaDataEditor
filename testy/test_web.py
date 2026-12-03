import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from web import app


class TestAplikacjiWebowej(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.przykladowy_rekord = {
            "id": 10,
            "indicator_name": "Ludność",
            "year": 2024,
            "order": 1,
            "value_change_percent": 12.5,
            "description_pl": "Liczba osób z Ukrainy",
        }

    def test_health_i_pliki_statyczne(self):
        resp_health = self.client.get("/health")
        self.assertEqual(resp_health.status_code, 200)
        self.assertEqual(resp_health.json(), {"status": "ok"})

        resp_css = self.client.get("/static/styles.css")
        self.assertEqual(resp_css.status_code, 200)
        self.assertIn("text/css", resp_css.headers["content-type"])

    @patch("web.app.pobierz_rekordy_wskaznika")
    @patch("web.app.pobierz_wskazniki")
    def test_strona_glowna_bez_wyboru_wskaznika(self, mock_wskazniki, mock_rekordy):
        mock_wskazniki.return_value = ["Bezrobocie", "Ludność"]

        resp = self.client.get("/")

        self.assertEqual(resp.status_code, 200)
        self.assertIn("Bezrobocie", resp.text)
        self.assertIn("Ludność", resp.text)
        self.assertIn("Wybierz wskaźnik z powyższej listy", resp.text)
        mock_rekordy.assert_not_called()

    @patch("web.app.pobierz_rekordy_wskaznika")
    @patch("web.app.pobierz_wskazniki")
    def test_strona_glowna_z_wybranym_wskaznikiem(self, mock_wskazniki, mock_rekordy):
        mock_wskazniki.return_value = ["Ludność"]
        mock_rekordy.return_value = [self.przykladowy_rekord]

        resp = self.client.get("/?wskaznik=Ludno%C5%9B%C4%87")

        self.assertEqual(resp.status_code, 200)
        mock_rekordy.assert_called_once_with("Ludność")
        self.assertIn("2024", resp.text)
        self.assertIn("Liczba osób z Ukrainy", resp.text)
        self.assertIn("/rekord/10", resp.text)

    @patch("web.app.pobierz_wskazniki", side_effect=RuntimeError("Brak połączenia z SQL Server"))
    def test_strona_glowna_obsluguje_blad_bazy(self, _mock_wskazniki):
        resp = self.client.get("/")

        self.assertEqual(resp.status_code, 503)
        self.assertIn("Błąd połączenia z bazą danych", resp.text)
        self.assertIn("Brak połączenia z SQL Server", resp.text)

    @patch("web.app.pobierz_rekord_po_id")
    def test_formularz_edycji_get_istniejacy_i_brakujacy_rekord(self, mock_pobierz):
        mock_pobierz.return_value = self.przykladowy_rekord
        resp_ok = self.client.get("/rekord/10")

        self.assertEqual(resp_ok.status_code, 200)
        self.assertIn("Edytujesz rekord (ID: 10)", resp_ok.text)
        self.assertIn('name="id"', resp_ok.text)
        self.assertIn("readonly", resp_ok.text)
        self.assertIn("<textarea", resp_ok.text)

        mock_pobierz.return_value = None
        resp_404 = self.client.get("/rekord/999")
        self.assertEqual(resp_404.status_code, 404)
        self.assertIn("Rekord o ID 999 nie istnieje", resp_404.text)

    @patch("web.app.zapisz_rekord_w_bazie")
    @patch("web.app.pobierz_rekord_po_id")
    def test_zapis_edycji_poprawne_dane_przekierowuje_prg(self, mock_pobierz, mock_zapisz):
        mock_pobierz.return_value = self.przykladowy_rekord
        mock_zapisz.return_value = 1

        resp = self.client.post(
            "/rekord/10",
            data={
                "id": "999",
                "indicator_name": "Ludność",
                "year": "2025",
                "order": "",
                "value_change_percent": "-5,2%",
                "description_pl": "Nowy opis",
            },
            follow_redirects=False,
        )

        self.assertEqual(resp.status_code, 303)
        self.assertIn("zapisano=10", resp.headers["location"])
        mock_zapisz.assert_called_once_with(
            10,
            {
                "indicator_name": "Ludność",
                "year": 2025,
                "order": None,
                "value_change_percent": -5.2,
                "description_pl": "Nowy opis",
            },
        )

    @patch("web.app.zapisz_rekord_w_bazie")
    @patch("web.app.pobierz_rekord_po_id")
    def test_zapis_edycji_bledy_walidacji_zwracaja_422_i_zachowuja_pola(self, mock_pobierz, mock_zapisz):
        mock_pobierz.return_value = self.przykladowy_rekord

        resp = self.client.post(
            "/rekord/10",
            data={
                "indicator_name": "Ludność",
                "year": "nie-liczba",
                "order": "2",
                "value_change_percent": "abc",
                "description_pl": "Zmieniony opis przed błędem",
            },
        )

        self.assertEqual(resp.status_code, 422)
        mock_zapisz.assert_not_called()
        self.assertIn("Wymagana liczba całkowita dla &#39;year&#39;", resp.text)
        self.assertIn("Wymagana liczba (np. 15.5) dla &#39;value_change_percent&#39;", resp.text)
        self.assertIn("nie-liczba", resp.text)
        self.assertIn("Zmieniony opis przed błędem", resp.text)

    @patch("web.app.zapisz_rekord_w_bazie", side_effect=RuntimeError("Timeout SQL"))
    @patch("web.app.pobierz_rekord_po_id")
    def test_zapis_edycji_blad_bazy_zwraca_503(self, mock_pobierz, _mock_zapisz):
        mock_pobierz.return_value = self.przykladowy_rekord

        resp = self.client.post(
            "/rekord/10",
            data={
                "indicator_name": "Ludność",
                "year": "2025",
                "order": "1",
                "value_change_percent": "10",
                "description_pl": "Opis",
            },
        )

        self.assertEqual(resp.status_code, 503)
        self.assertIn("Nie udało się zapisać zmian w bazie: Timeout SQL", resp.text)


if __name__ == "__main__":
    unittest.main()
