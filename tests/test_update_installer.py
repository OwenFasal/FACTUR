import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import update_installer
from app.update_installer import UpdateInstallError, get_install_target


class UpdateInstallerTests(unittest.TestCase):
    def test_source_run_cannot_replace_the_python_interpreter(self):
        with patch.object(update_installer.sys, "frozen", False, create=True):
            with self.assertRaisesRegex(UpdateInstallError, "aplicación instalada"):
                get_install_target()

    def test_mac_install_target_is_the_containing_app_bundle(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory) / "FACTUR.app" / "Contents" / "MacOS" / "FACTUR"
            executable.parent.mkdir(parents=True)
            executable.touch()
            app_bundle = executable.parents[2]

            with patch.object(update_installer.sys, "frozen", True, create=True), patch.object(
                update_installer.sys, "platform", "darwin"
            ), patch.object(update_installer.sys, "executable", str(executable)):
                target = get_install_target()

        self.assertEqual(target.system, "Darwin")
        self.assertEqual(target.path, app_bundle.resolve())

    def test_mac_install_target_requires_a_writable_app_parent(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory) / "FACTUR.app" / "Contents" / "MacOS" / "FACTUR"
            executable.parent.mkdir(parents=True)
            executable.touch()

            with patch.object(update_installer.sys, "frozen", True, create=True), patch.object(
                update_installer.sys, "platform", "darwin"
            ), patch.object(update_installer.sys, "executable", str(executable)), patch(
                "app.update_installer._check_writable",
                side_effect=UpdateInstallError("not writable"),
            ):
                with self.assertRaisesRegex(UpdateInstallError, "not writable"):
                    get_install_target()
