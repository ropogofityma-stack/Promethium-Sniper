import hashlib
import io
import json
import os
import sys
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

import promethium_sniper as app
import PromethiumSniperSetup as setup


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.payload = b"MZ" + b"example executable" * 100
        self.asset = {
            "name": setup.APP_ASSET,
            "browser_download_url": "https://example.invalid/app",
            "size": len(self.payload),
            "digest": "sha256:" + hashlib.sha256(self.payload).hexdigest(),
        }

    def test_latest_asset(self):
        response = io.BytesIO(json.dumps({"assets": [self.asset]}).encode())
        with patch.object(setup.urllib.request, "urlopen", return_value=response):
            self.assertEqual(setup.latest_asset(), self.asset)

    def test_install_and_update_preserve_data(self):
        data = self.folder / "promethium_sniper_data.json"
        data.write_text("existing data", encoding="utf-8")
        with patch.object(setup.urllib.request, "urlopen",
                          side_effect=lambda *a, **k: io.BytesIO(self.payload)):
            target = setup.download_app(self.asset, self.folder)
            self.assertEqual(target.read_bytes(), self.payload)
            self.assertEqual(setup.download_app(self.asset, self.folder), target)
        self.assertEqual(data.read_text(encoding="utf-8"), "existing data")
        self.assertEqual(len(list(self.folder.iterdir())), 2)

    def test_invalid_download_keeps_previous_app(self):
        target = self.folder / setup.APP_ASSET
        target.write_bytes(b"previous")
        for asset in (dict(self.asset, size=1), dict(self.asset, digest="sha256:wrong")):
            with self.subTest(asset=asset):
                with patch.object(setup.urllib.request, "urlopen",
                                  return_value=io.BytesIO(self.payload)):
                    with self.assertRaises(RuntimeError):
                        setup.download_app(asset, self.folder)
                self.assertEqual(target.read_bytes(), b"previous")
                self.assertEqual(list(self.folder.iterdir()), [target])

    def test_default_install_location(self):
        with patch.dict(os.environ, {"LOCALAPPDATA": str(self.folder)}):
            self.assertEqual(setup.install_default(), self.folder / "Programs" / "Promethium Sniper")

    def test_selected_location_gets_app_subfolder(self):
        downloads = self.folder / "Downloads"
        destination = downloads / setup.APP_FOLDER
        self.assertEqual(setup.installation_folder(downloads), destination)
        self.assertEqual(setup.installation_folder(destination), destination)
        self.assertEqual(setup.installation_folder(self.folder / "promethium sniper"),
                         self.folder / "promethium sniper")

    @unittest.skipUnless(os.name == "nt", "Windows shortcuts require Windows")
    def test_shortcuts_in_temporary_folders(self):
        target = Path(sys.executable)
        desktop, start = self.folder / "Desktop", self.folder / "Start Menu"
        setup.create_shortcuts(target, (desktop, start))
        for folder in (desktop, start):
            self.assertTrue((folder / "Promethium Sniper.lnk").is_file())


class AppTests(unittest.TestCase):
    def test_generation_helpers(self):
        settings = dict(app.DEFAULT_SETTINGS, use_letters=False, use_digits=True,
                        use_underscore=False, use_dot=True)
        charset = app.make_charset(settings)
        self.assertEqual(app.theoretical_count(2, 2, charset, True), 100)
        self.assertFalse(app.valid_candidate(".1", settings))
        self.assertTrue(app.valid_candidate("1.2", settings))

    def test_gui_startup(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        root.withdraw()
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / "data.json"
            with patch.object(app, "DATA_FILE", data):
                instance = app.PromethiumApp(root)
                root.update_idletasks()
                self.assertEqual(len(instance.tabs.tabs()), 3)
                instance._save_data()
                self.assertTrue(data.exists())

    def test_installer_gui_startup(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        root.withdraw()
        self.addCleanup(root.destroy)
        setup.Installer(root)
        root.update_idletasks()


if __name__ == "__main__":
    unittest.main()
