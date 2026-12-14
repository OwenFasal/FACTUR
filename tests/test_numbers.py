import unittest

from app.core.numbers import parse_localized_number


class LocalizedNumberTests(unittest.TestCase):
    def test_parses_common_decimal_and_grouping_formats(self):
        self.assertEqual(parse_localized_number("1.234,56 €"), 1234.56)
        self.assertEqual(parse_localized_number("1,234.56"), 1234.56)
        self.assertEqual(parse_localized_number("2 500,00"), 2500.0)

    def test_rejects_invalid_and_non_finite_values(self):
        self.assertIsNone(parse_localized_number(""))
        self.assertIsNone(parse_localized_number("12,3,4"))
        self.assertIsNone(parse_localized_number("nan"))
        self.assertIsNone(parse_localized_number("inf"))
