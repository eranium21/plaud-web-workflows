from pathlib import Path
import unittest

from plaud_web_workflows.cli import read_batch_mapping


class BatchMappingTest(unittest.TestCase):
    def test_read_json_mapping(self):
        path = Path(self.id().replace(".", "_") + ".json")
        self.addCleanup(lambda: path.exists() and path.unlink())
        path.write_text('{"abc": "Title"}', encoding="utf-8")

        self.assertEqual(read_batch_mapping(path), {"abc": "Title"})

    def test_read_csv_mapping(self):
        path = Path(self.id().replace(".", "_") + ".csv")
        self.addCleanup(lambda: path.exists() and path.unlink())
        path.write_text("recording_id,title\nabc,Title\n", encoding="utf-8")

        self.assertEqual(read_batch_mapping(path), {"abc": "Title"})


if __name__ == "__main__":
    unittest.main()
