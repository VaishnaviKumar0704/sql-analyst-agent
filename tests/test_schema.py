import unittest
from pathlib import Path

from core.schema import get_schema, schema_to_prompt


DATABASE = Path(__file__).resolve().parents[1] / "data" / "chinook.db"


class SchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = get_schema(DATABASE)

    def test_finds_eleven_tables(self):
        self.assertEqual(len(self.schema), 11)

    def test_track_references_album(self):
        track_foreign_keys = self.schema["Track"]["foreign_keys"]
        self.assertTrue(
            any(
                key["table"] == "Album" and key["referenced_column"] == "AlbumId"
                for key in track_foreign_keys
            )
        )

    def test_prompt_mentions_invoice_and_customer(self):
        prompt = schema_to_prompt(self.schema)
        self.assertIn("Invoice", prompt)
        self.assertIn("Customer", prompt)


if __name__ == "__main__":
    unittest.main()
