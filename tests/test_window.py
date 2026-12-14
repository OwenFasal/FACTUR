import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from app.core.storage import save_document
from app.window import MainWindow


class MainWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database = Path(self.temp_dir.name) / "factur.db"
        self.database_path = patch(
            "app.core.storage.database_path", return_value=database
        )
        self.database_path.start()
        self.addCleanup(self.database_path.stop)
        self.addCleanup(self.temp_dir.cleanup)
        self.window = MainWindow()
        self.addCleanup(self.window.close)

    def test_ui_keeps_main_actions_available_and_shows_history(self):
        self.assertEqual(self.window.tabs.count(), 2)
        self.assertFalse(self.window.windowIcon().isNull())
        self.assertEqual(self.window.history_table.rowCount(), 0)
        self.assertFalse(self.window.history_view_button.isEnabled())
        self.assertFalse(self.window.history_export_button.isEnabled())
        self.assertFalse(self.window.history_delete_button.isEnabled())

    def test_history_search_and_selection_enable_document_actions(self):
        save_document(
            {
                "number": "F-2026-001",
                "type": "Factura",
                "date": "14/12/2026",
                "total": 121.0,
                "client": {"name": "Cliente Demo"},
            }
        )
        self.window.refresh_history()
        self.assertEqual(self.window.history_table.rowCount(), 1)

        self.window.history_table.selectRow(0)
        self.assertTrue(self.window.history_view_button.isEnabled())
        self.assertTrue(self.window.history_export_button.isEnabled())
        self.assertTrue(self.window.history_delete_button.isEnabled())

        self.window.history_search.setText("14/12/2026")
        self.assertEqual(self.window.history_table.rowCount(), 1)

        self.window.history_search.setText("no existe")
        self.assertEqual(self.window.history_table.rowCount(), 0)
        self.assertFalse(self.window.history_view_button.isEnabled())
        self.assertFalse(self.window.history_export_button.isEnabled())

    def test_saved_document_details_include_issuer_client_and_line_items(self):
        document = {
            "number": "F-2026-002",
            "type": "Factura",
            "date": "15/12/2026",
            "total": 121.0,
            "payload": {
                "issuer": {"name": "FACTUR Studio", "nif": "A123"},
                "client": {"name": "Cliente Demo", "nif": "B123"},
                "items": [
                    {"description": "Diseño", "quantity": 2, "price": 50.0}
                ],
                "subtotal": 100.0,
                "vat_rate": 21.0,
                "vat": 21.0,
                "total": 121.0,
                "payment": "Transferencia bancaria",
            },
        }

        details = self.window._document_details_text(document)

        self.assertIn("FACTUR Studio", details)
        self.assertIn("Cliente Demo", details)
        self.assertIn("Diseño — 2 × 50,00 € = 100,00 €", details)
        self.assertIn("Método de pago: Transferencia bancaria", details)

    def test_localized_amounts_update_totals_and_invalid_input_is_flagged(self):
        self.window.table.item(0, 0).setText("Diseño")
        self.window.table.item(0, 1).setText("2")
        self.window.table.item(0, 2).setText("1.234,50")
        self.assertEqual(self.window.subtotal_label.text(), "2.469,00 €")
        self.assertEqual(self.window.total_label.text(), "2.987,49 €")

        self.window.table.item(0, 2).setText("NaN")
        self.assertEqual(self.window.total_label.text(), "—")
        with self.assertRaisesRegex(ValueError, "precio válido"):
            self.window.collect_items()
