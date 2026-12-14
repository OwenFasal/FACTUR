import unittest

from app.update_checker import find_release_update, newer_version, parse_version


class UpdateCheckerTests(unittest.TestCase):
    def make_release(self, name="FACTUR.exe", url=None, digest=None, size=100):
        return {
            "tag_name": "v1.4.0",
            "assets": [
                {
                    "name": name,
                    "browser_download_url": url
                    or f"https://github.com/OwenFasal/FACTUR/releases/download/v1.4.0/{name}",
                    "digest": digest or f"sha256:{'a' * 64}",
                    "size": size,
                }
            ],
        }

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

    def test_selects_platform_specific_update_asset(self):
        windows_update = find_release_update(
            "1.3.0", self.make_release(), system="Windows", machine="AMD64"
        )
        mac_release = self.make_release(
            name="FACTUR-mac-arm64-unsigned.dmg",
            size=200,
        )
        mac_update = find_release_update(
            "1.3.0", mac_release, system="Darwin", machine="arm64"
        )

        self.assertEqual(windows_update.version, "1.4.0")
        self.assertEqual(windows_update.asset_name, "FACTUR.exe")
        self.assertEqual(mac_update.asset_name, "FACTUR-mac-arm64-unsigned.dmg")

    def test_update_requires_trusted_url_digest_and_size(self):
        bad_url = self.make_release(url="https://example.com/FACTUR.exe")
        bad_digest = self.make_release(digest="sha256:123")
        bad_size = self.make_release(size=0)

        for release in (bad_url, bad_digest, bad_size):
            with self.subTest(release=release):
                with self.assertRaises(ValueError):
                    find_release_update(
                        "1.3.0", release, system="Windows", machine="AMD64"
                    )

    def test_no_update_is_offered_without_a_matching_package(self):
        release = self.make_release(name="FACTUR-mac-x86_64-unsigned.dmg")

        update = find_release_update(
            "1.3.0", release, system="Darwin", machine="arm64"
        )

        self.assertIsNone(update)
