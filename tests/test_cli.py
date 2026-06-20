from pathlib import Path
import unittest

from plaud_web_workflows.cli import (
    audio_extension_from_url,
    read_batch_mapping,
    resolve_audio_output_path,
    safe_filename,
)


class BatchMappingTest(unittest.TestCase):
    def test_read_json_mapping(self):
        path = Path(self.id().replace(".", "_") + ".json")
        self.addCleanup(lambda: path.exists() and path.unlink())
        path.write_text('{"abc": "Title"}', encoding="utf-8")

        self.assertEqual(read_batch_mapping(path), {"abc": "Title"})


class AudioExportPathTest(unittest.TestCase):
    def test_safe_filename_replaces_path_separators(self):
        self.assertEqual(safe_filename('Client / "Review"?', "fallback"), "Client - Review")

    def test_audio_extension_from_url(self):
        self.assertEqual(audio_extension_from_url("https://example.test/file.mp3?x=1", opus=False), ".mp3")
        self.assertEqual(audio_extension_from_url("https://example.test/file", opus=False), ".mp3")
        self.assertEqual(audio_extension_from_url("https://example.test/file.mp3", opus=True), ".opus")

    def test_resolve_audio_output_path_uses_detail_title(self):
        path = resolve_audio_output_path(
            recording_id="abcdef123456",
            detail={"data": {"file_name": "Client / Review"}},
            url="https://example.test/audio.m4a?sig=1",
            output=None,
            output_dir=Path("exports"),
            opus=False,
        )
        self.assertEqual(path, Path("exports") / "Client - Review.m4a")

    def test_read_csv_mapping(self):
        path = Path(self.id().replace(".", "_") + ".csv")
        self.addCleanup(lambda: path.exists() and path.unlink())
        path.write_text("recording_id,title\nabc,Title\n", encoding="utf-8")

        self.assertEqual(read_batch_mapping(path), {"abc": "Title"})


if __name__ == "__main__":
    unittest.main()
