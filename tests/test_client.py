import json
from pathlib import Path
import tempfile
import unittest

from plaud_web_workflows.client import PlaudWebClient


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        if isinstance(self.payload, bytes):
            return self.payload
        return json.dumps(self.payload).encode("utf-8")


class PlaudWebClientTest(unittest.TestCase):
    def test_bearer_prefix_is_added(self):
        client = PlaudWebClient("abc")
        self.assertEqual(client.token, "bearer abc")

    def test_region_redirect_retries_with_regional_api(self):
        calls = []

        def opener(request, timeout=45):
            calls.append(request.full_url)
            if len(calls) == 1:
                return FakeResponse(
                    {
                        "status": -302,
                        "data": {"domains": {"api": "https://api-euc1.plaud.ai"}},
                    }
                )
            return FakeResponse({"status": 0, "ok": True})

        client = PlaudWebClient("bearer abc", opener=opener)
        payload = client.get("/user/stat/file")

        self.assertEqual(payload, {"status": 0, "ok": True})
        self.assertEqual(
            calls,
            [
                "https://api.plaud.ai/user/stat/file",
                "https://api-euc1.plaud.ai/user/stat/file",
            ],
        )

    def test_download_url_writes_bytes(self):
        def opener(request, timeout=120):
            return FakeResponse(b"audio")

        client = PlaudWebClient("bearer abc", opener=opener)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audio.mp3"
            size = client.download_url("https://example.test/audio.mp3", path)

            self.assertEqual(size, 5)
            self.assertEqual(path.read_bytes(), b"audio")


if __name__ == "__main__":
    unittest.main()
