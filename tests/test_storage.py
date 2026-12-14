import os
import tempfile
import unittest
from unittest.mock import patch

from app.core.storage import delete_document, list_documents, next_document_number, save_document


class DocumentStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.environment = patch.dict(os.environ, {"XDG_DATA_HOME": self.temp_dir.name})
        self.platform = patch("app.core.storage.sys.platform", "linux")
        self.environment.start()
        self.platform.start()
        self.addCleanup(self.platform.stop)
        self.addCleanup(self.environment.stop)
        self.addCleanup(self.temp_dir.cleanup)

    def test_save_list_delete_and_generate_document_numbers(self):
        payload = {
            "number": "F-2026-001",
            "type": "Factura",
            "date": "14/12/2026",
            "total": 121.0,
            "client": {"name": "Cliente"},
        }

        document_id = save_document(payload)

        self.assertEqual(list_documents()[0]["payload"], payload)
        self.assertEqual(next_document_number("Factura", 2026), "F-2026-002")
        self.assertEqual(next_document_number("Recibo", 2026), "R-2026-001")
        self.assertTrue(delete_document(document_id))
        self.assertEqual(list_documents(), [])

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
