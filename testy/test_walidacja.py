import unittest
from edycja.walidacja import waliduj_dane_rekordu, waliduj_wartosc


class TestWalidatoraBazy(unittest.TestCase):
    def test_puste_pola_zwracaja_none(self):
        for val in ("", "   ", " \t \n ", None):
            with self.subTest(val=val):
                self.assertIsNone(waliduj_wartosc(val, "year"))

    def test_kolumny_calkowite(self):
        self.assertEqual(waliduj_wartosc("2024", "year"), 2024)
        self.assertEqual(waliduj_wartosc("2024", "Year"), 2024)
        self.assertEqual(waliduj_wartosc(" 5 ", "order"), 5)
        self.assertEqual(waliduj_wartosc("123", "id"), 123)

        for bad in ("rok 2024", "2024.5", "20,5"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                waliduj_wartosc(bad, "year")

    def test_kolumny_procentowe(self):
        self.assertEqual(waliduj_wartosc("15.5", "value_change_percent"), 15.5)
        self.assertEqual(waliduj_wartosc("15,5", "Value_Share_Percent"), 15.5)
        self.assertEqual(waliduj_wartosc(" 12% ", "value_change_percent"), 12.0)
        self.assertEqual(waliduj_wartosc("-5,2%", "value_share_percent"), -5.2)
        self.assertEqual(waliduj_wartosc("0", "value_change_percent"), 0.0)

        for bad in ("brak danych", "15.5.5", "inf", "-inf", "nan"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                waliduj_wartosc(bad, "value_change_percent")

    def test_kolumny_tekstowe(self):
        self.assertEqual(waliduj_wartosc("Zażółć gęślą jaźń", "info_pl"), "Zażółć gęślą jaźń")
        self.assertEqual(waliduj_wartosc("123", "teryt"), "123")
        self.assertEqual(waliduj_wartosc("15.5%", "value_pl"), "15.5%")

    def test_waliduj_dane_rekordu(self):
        kolumny = ["id", "indicator_name", "year", "order", "value_change_percent", "description_pl"]

        dane, bledy = waliduj_dane_rekordu(
            {"id": "999", "indicator_name": "Ludność", "year": "2025", "order": "", "value_change_percent": "-5,2%", "description_pl": "Opis"},
            kolumny,
        )
        self.assertEqual(bledy, {})
        self.assertEqual(dane, {"indicator_name": "Ludność", "year": 2025, "order": None, "value_change_percent": -5.2, "description_pl": "Opis"})

        _, bledy_wiele = waliduj_dane_rekordu(
            {"indicator_name": "Ludność", "year": "2025.5", "order": "1", "value_change_percent": "błąd", "description_pl": "Opis"},
            kolumny,
        )
        self.assertEqual(set(bledy_wiele.keys()), {"year", "value_change_percent"})
