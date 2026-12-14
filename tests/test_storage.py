import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.core.storage import (
    delete_document,
    list_documents,
    list_presets,
    next_document_number,
    save_document,
    save_document_once,
    save_preset,
)


class DocumentStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = patch(
            "app.core.storage.database_path",
            return_value=Path(self.temp_dir.name) / "factur.db",
        )
        self.database_path.start()
        self.addCleanup(self.database_path.stop)
        self.addCleanup(self.temp_dir.cleanup)

    def test_save_list_delete_and_generate_document_numbers(self):
        payload = {
            "number": "2026 001",
            "type": "Factura",
            "date": "14/12/2026",
            "total": 121.0,
            "client": {"name": "Cliente"},
        }

        document_id = save_document(payload)

        self.assertEqual(list_documents()[0]["payload"], payload)
        self.assertEqual(next_document_number("Factura", 2026), "2026 002")
        self.assertEqual(next_document_number("Recibo", 2026), "2026 002")
        self.assertTrue(delete_document(document_id))
        self.assertEqual(list_documents(), [])
        self.assertEqual(next_document_number("Factura", 2026), "2026 002")

    def test_duplicate_document_numbers_are_rejected(self):
        payload = {
            "number": "F-2026-001",
            "type": "Factura",
            "date": "14/12/2026",
            "total": 121.0,
        }
        save_document(payload)

        with self.assertRaises(ValueError):
            save_document(payload)

    def test_numbering_continues_from_existing_legacy_numbers_across_document_types(self):
        save_document(
            {
                "number": "F-2026-001",
                "type": "Factura",
                "date": "14/12/2026",
                "total": 10,
            }
        )
        save_document(
            {
                "number": "R-2026-004",
                "type": "Recibo",
                "date": "14/12/2026",
                "total": 20,
            }
        )

        self.assertEqual(next_document_number("Factura", 2026), "2026 005")

    def test_save_document_once_is_idempotent_but_rejects_changed_payload(self):
        payload = {
            "number": "2026 001",
            "type": "Factura",
            "date": "14/12/2026",
            "total": 121.0,
        }

        document_id = save_document_once(payload)

        self.assertEqual(save_document_once(payload), document_id)
        self.assertEqual(len(list_documents()), 1)
        changed_payload = {**payload, "total": 150.0}
        with self.assertRaises(ValueError):
            save_document_once(changed_payload)

    def test_presets_are_persisted_by_category_and_can_be_replaced(self):
        save_preset("emisor", "Tienda", {"name": "FACTUR"})
        save_preset("emisor", "Tienda", {"name": "FACTUR Studio"})
        save_preset("cliente", "Tienda", {"name": "Cliente"})

        emisor_presets = list_presets("emisor")
        self.assertEqual(len(emisor_presets), 1)
        self.assertEqual(emisor_presets[0]["name"], "Tienda")
        self.assertEqual(
            emisor_presets[0]["payload"], {"name": "FACTUR Studio"}
        )
        self.assertEqual(list_presets("cliente")[0]["payload"], {"name": "Cliente"})
