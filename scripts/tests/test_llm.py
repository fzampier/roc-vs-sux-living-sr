import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import llm  # noqa: E402

KEYS_FILE = """ANTHROPIC

sk-ant-secret-1



Kimi

sk-kimi-secret-2

Z.ai

zai-secret-3

OpenAI

sk-openai-secret-4
"""


class FakeSend:
    """Stands in for urllib: returns (status, headers, body_bytes) from a script, records requests."""

    def __init__(self, script):
        self.script = list(script)
        self.requests = []

    def __call__(self, request, timeout):
        self.requests.append(request)
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def ok(body):
    return 200, {}, json.dumps(body).encode()


def http_error(code, headers=None):
    return urllib.error.HTTPError("https://x", code, "err", headers or {}, io.BytesIO(b'{"error": "nope"}'))


class Keys(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "api.md"
        self.path.write_text(KEYS_FILE, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_key_file_layout(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(llm.load_key("moonshot", self.path), "sk-kimi-secret-2")
            self.assertEqual(llm.load_key("zai", self.path), "zai-secret-3")
            self.assertEqual(llm.load_key("openai", self.path), "sk-openai-secret-4")

    def test_environment_wins(self):
        with mock.patch.dict(os.environ, {"ZAI_API_KEY": "from-env"}, clear=True):
            self.assertEqual(llm.load_key("zai", self.path), "from-env")

    def test_missing_key_raises_without_secrets(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(llm.LLMError) as ctx:
                llm.load_key("deepseek", self.path)
        self.assertNotIn("secret", str(ctx.exception))


class Transport(unittest.TestCase):
    def test_retry_after_is_honoured(self):
        send, slept = FakeSend([http_error(429, {"Retry-After": "3"}), ok({"choices": []})]), []
        status, body, _ = llm.post_json("https://x", {}, {}, 10, send=send, sleep=slept.append)
        self.assertEqual((status, body, slept), (200, {"choices": []}, [3.0]))

    def test_server_errors_retry_with_backoff_then_raise(self):
        send, slept = FakeSend([http_error(500)] * 5), []
        with self.assertRaises(llm.LLMError):
            llm.post_json("https://x", {}, {}, 10, send=send, sleep=slept.append)
        self.assertEqual(len(send.requests), 5)
        self.assertEqual(slept, [2.0, 4.0, 8.0, 16.0])

    def test_timeouts_and_connection_errors_retry(self):
        send = FakeSend([TimeoutError("slow"), urllib.error.URLError("reset"), ok({"ok": 1})])
        _, body, _ = llm.post_json("https://x", {}, {}, 10, send=send, sleep=lambda s: None)
        self.assertEqual(body, {"ok": 1})

    def test_client_error_is_not_retried(self):
        send = FakeSend([http_error(400)])
        with self.assertRaises(llm.LLMError) as ctx:
            llm.post_json("https://x", {"Authorization": "Bearer sk-hidden"}, {}, 10, send=send, sleep=lambda s: None)
        self.assertEqual(len(send.requests), 1)
        self.assertIn("400", str(ctx.exception))
        self.assertNotIn("sk-hidden", str(ctx.exception))

    def test_ok_status_with_error_body_is_retried(self):
        send = FakeSend([ok({"error": {"message": "upstream"}}), ok({"choices": [1]})])
        _, body, _ = llm.post_json("https://x", {}, {}, 10, send=send, sleep=lambda s: None)
        self.assertEqual(body, {"choices": [1]})


class Requests(unittest.TestCase):
    def test_openai_compatible_chat(self):
        send = FakeSend([ok({"choices": [{"message": {"content": "{}"}}]})])
        with mock.patch.dict(os.environ, {"ZAI_API_KEY": "zai-key-secret"}, clear=True):
            call = llm.chat("zai", "glm-5.3-flash", [{"role": "user", "content": "hi"}],
                            {"temperature": 0}, send=send)
        req = send.requests[0]
        self.assertEqual(req.full_url, "https://api.z.ai/api/paas/v4/chat/completions")
        sent = json.loads(req.data)
        self.assertEqual((sent["model"], sent["temperature"]), ("glm-5.3-flash", 0))
        self.assertEqual(req.get_header("Authorization"), "Bearer zai-key-secret")
        self.assertEqual(call["response"]["choices"][0]["message"]["content"], "{}")
        self.assertEqual(call["request"]["model"], "glm-5.3-flash")
        self.assertNotIn("zai-key-secret", json.dumps(call))  # the archived call never holds the key


if __name__ == "__main__":
    unittest.main()
