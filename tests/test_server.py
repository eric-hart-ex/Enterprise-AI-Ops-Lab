import json
import os
import subprocess
import sys
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from server import config, valid_messages


class UnitTests(unittest.TestCase):
    def test_messages(self):
        self.assertTrue(valid_messages([{"role": "user", "content": "测试"}]))
        self.assertFalse(valid_messages([{"role": "invalid", "content": "test"}]))
        self.assertFalse(valid_messages({"role": "user", "content": "test"}))
        self.assertFalse(valid_messages([{"role": "user", "content": "x" * 60001}]))

    def test_config(self):
        with patch.dict(os.environ, {"AI_API_KEY": "", "AI_MODEL": ""}):
            self.assertFalse(bool(config()["key"] and config()["model"]))


class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = {**os.environ, "PORT": "18765", "AI_API_KEY": "", "AI_MODEL": ""}
        cls.proc = subprocess.Popen([sys.executable, str(ROOT / "server.py")],
                                    env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        cls.url = "http://127.0.0.1:18765"
        for _ in range(40):
            try:
                urllib.request.urlopen(cls.url + "/api/status", timeout=1).close()
                return
            except OSError:
                time.sleep(.1)
        cls.proc.terminate()
        raise RuntimeError("Server failed to start")

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        cls.proc.wait(timeout=5)

    def test_status(self):
        with urllib.request.urlopen(self.url + "/api/status") as r:
            self.assertEqual(json.load(r), {"enabled": False})

    def test_home(self):
        with urllib.request.urlopen(self.url) as r:
            self.assertIn(b"Enterprise AI Ops Lab", r.read())

    def test_block_internal(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(self.url + "/server.py")
        self.assertEqual(cm.exception.code, 404)

    def test_missing_credentials(self):
        req = urllib.request.Request(self.url + "/api/generate",
            data=b'{"messages":[{"role":"user","content":"hello"}]}',
            headers={"Content-Type": "application/json"}, method="POST")
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(req)
        self.assertEqual(cm.exception.code, 503)

    def test_bad_origin(self):
        req = urllib.request.Request(self.url + "/api/generate", data=b"{}",
            headers={"Content-Type": "application/json", "Origin": "https://example.org"}, method="POST")
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(req)
        self.assertEqual(cm.exception.code, 403)


if __name__ == "__main__":
    unittest.main()
