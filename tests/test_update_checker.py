import unittest

from app.update_checker import newer_version, parse_version


class UpdateCheckerTests(unittest.TestCase):
    def test_newer_release_is_detected(self):
        self.assertEqual(newer_version("1.0.0", "v1.0.1"), "1.0.1")
        self.assertEqual(newer_version("1.1.0", "v1.2.0"), "1.2.0")

    def test_equal_or_older_release_is_not_detected(self):
        self.assertIsNone(newer_version("1.0.1", "v1.0.1"))
        self.assertIsNone(newer_version("1.0.2", "v1.0.1"))
        self.assertIsNone(newer_version("1.2.0", "v1.1.0"))

    def test_invalid_version_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_version("latest")
