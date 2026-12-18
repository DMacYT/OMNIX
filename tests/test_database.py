import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import database


class ChatDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"
        self.path_patch = patch.object(database, "DB_PATH", self.db_path)
        self.path_patch.start()
        self.db = database.ChatDatabase()

    def tearDown(self):
        self.db.close()
        self.path_patch.stop()
        self.temp_dir.cleanup()

    def test_create_add_and_search_conversation(self):
        chat_id = self.db.create_conversation()
        self.db.add_message(chat_id, "user", "How do Python decorators work?")
        self.db.add_message(chat_id, "assistant", "A decorator wraps a callable.")
        rows = self.db.list_conversations("decorators")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], chat_id)
        self.assertEqual(len(self.db.get_messages(chat_id)), 2)

    def test_settings_persist(self):
        self.db.set_setting("temperature", "0.35")
        self.assertEqual(self.db.get_setting("temperature"), "0.35")
        self.assertEqual(self.db.get_setting("missing", "fallback"), "fallback")

    def test_document_storage_and_retrieval(self):
        self.db.add_document("notes.txt", "C:/notes.txt", "Python uses indentation to define code blocks.")
        results = self.db.get_relevant_documents("Explain Python indentation")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "notes.txt")

    def test_clear_conversation_keeps_conversation(self):
        chat_id = self.db.create_conversation()
        self.db.add_message(chat_id, "user", "Temporary question")
        self.db.clear_conversation(chat_id)
        self.assertEqual(len(self.db.get_messages(chat_id)), 0)
        self.assertEqual(len(self.db.list_conversations()), 1)


if __name__ == "__main__":
    unittest.main()
