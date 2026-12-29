import json
import os
import subprocess
import sys
import time
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import server
from server import config, valid_messages


class UnitTests(unittest.TestCase):
    def test_messages(self):
        self.assertTrue(valid_messages([{"role": "user", "content": "测试"}]))
        self.assertFalse(valid_messages([{"role": "invalid", "content": "test"}]))
        self.assertFalse(valid_messages({"role": "user", "content": "test"}))
        self.assertFalse(valid_messages([{"role": "user", "content": "x" * 60001}]))

    def test_config(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "openai", "AI_API_KEY": "", "AI_MODEL": ""}):
            self.assertFalse(bool(config()["key"] and config()["model"]))


class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = {**os.environ, "PORT": "18765", "AI_PROVIDER": "openai", "AI_API_KEY": "", "AI_MODEL": ""}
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


class FakeOllama(BaseHTTPRequestHandler):
    models = [{"name": "qwen3.5:4b"}]
    payload = None
    auth = None
    answer = "本地模型测试成功"

    def reply(self, data):
        body = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/api/tags":
            return self.send_error(404)
        self.reply({"models": type(self).models})

    def do_POST(self):
        if self.path != "/api/chat":
            return self.send_error(404)
        type(self).payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        type(self).auth = self.headers.get("Authorization")
        self.reply({"message": {"role": "assistant", "content": type(self).answer}})

    def log_message(self, *args):
        pass


class OllamaTests(unittest.TestCase):
    def setUp(self):
        self.upstream = ThreadingHTTPServer(("127.0.0.1", 0), FakeOllama)
        self.gateway = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        self.addCleanup(self.upstream.server_close)
        self.addCleanup(self.gateway.server_close)
        for svc in (self.upstream, self.gateway):
            t = threading.Thread(target=svc.serve_forever, daemon=True)
            t.start()
            self.addCleanup(svc.shutdown)
        self.url = "http://127.0.0.1:" + str(self.gateway.server_port)
        self.env = patch.dict(os.environ, {"AI_PROVIDER": "ollama", "AI_MODEL": "",
                                            "AI_API_KEY": "must-not-be-sent"})
        self.env.start()
        self.addCleanup(self.env.stop)
        cfg = config()
        self.assertEqual(cfg["base"], "http://127.0.0.1:11434")
        self.assertEqual(cfg["model"], "qwen3.5:4b")
        self.assertEqual(cfg["key"], "")
        cfg["base"] = "http://127.0.0.1:" + str(self.upstream.server_port)
        for target, value in (("server.config", lambda: cfg), ("server.PORT", self.gateway.server_port)):
            p = patch(target, value)
            p.start()
            self.addCleanup(p.stop)
        FakeOllama.models = [{"name": "qwen3.5:4b"}]
        FakeOllama.answer = "本地模型测试成功"

    def test_status_and_generate(self):
        with urllib.request.urlopen(self.url + "/api/status") as resp:
            result = json.load(resp)
            self.assertTrue(result["enabled"])
            self.assertEqual(result["provider"], "ollama")
        req = urllib.request.Request(self.url + "/api/generate",
            data=json.dumps({"messages": [{"role": "user", "content": "你好"}]}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req) as resp:
            self.assertEqual(json.load(resp), {"text": "本地模型测试成功"})
        self.assertEqual(FakeOllama.payload["model"], "qwen3.5:4b")
        self.assertIs(FakeOllama.payload["think"], False)
        self.assertIs(FakeOllama.payload["stream"], False)
        self.assertEqual(FakeOllama.payload["options"]["num_ctx"], 4096)
        self.assertIsNone(FakeOllama.auth)

    def test_missing_model(self):
        FakeOllama.models = []
        with urllib.request.urlopen(self.url + "/api/status") as resp:
            self.assertFalse(json.load(resp)["enabled"])

    def test_empty_answer(self):
        FakeOllama.answer = ""
        req = urllib.request.Request(self.url + "/api/generate",
            data=b'{"messages":[{"role":"user","content":"hello"}]}',
            headers={"Content-Type": "application/json"}, method="POST")
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(req)
        self.assertEqual(cm.exception.code, 502)


if __name__ == "__main__":
    unittest.main()
