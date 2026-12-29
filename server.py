"""Local, zero-dependency static server and optional AI gateway.

Run: python server.py. The server binds to 127.0.0.1 only.
Set AI_API_KEY and AI_MODEL in your local environment to enable the gateway.
"""
import json
import os
import urllib.error
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
PORT = int(os.environ.get("PORT", "8765"))
MAX_REQUEST = 256 * 1024
ALLOWED_ROLES = {"system", "user", "assistant"}


def config():
    return {
        "key": os.getenv("AI_API_KEY", "").strip(),
        "model": os.getenv("AI_MODEL", "").strip(),
        "base": os.getenv("AI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
    }


def valid_messages(messages):
    return (
        isinstance(messages, list)
        and 1 <= len(messages) <= 12
        and all(
            isinstance(m, dict)
            and m.get("role") in ALLOWED_ROLES
            and isinstance(m.get("content"), str)
            and len(m["content"]) <= 60000
            for m in messages
        )
    )


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] == "/api/status":
            cfg = config()
            self.send_json(200, {"enabled": bool(cfg["key"] and cfg["model"])})
        else:
            # Protect source/config files and expose only the required app assets.
            path = urlparse(self.path).path
            if path not in ("/", "/index.html") and not path.startswith("/assets/"):
                return self.send_json(404, {"error": "Not found"})
            if ".." in path or "%2e" in path.lower():
                return self.send_json(404, {"error": "Not found"})
            super().do_GET()

    def do_POST(self):
        if self.path != "/api/generate":
            return self.send_json(404, {"error": "Not found"})
        if self.headers.get("Host", "").lower() not in {
            f"127.0.0.1:{PORT}", f"localhost:{PORT}"
        }:
            return self.send_json(403, {"error": "仅允许本机访问。"})
        origin = self.headers.get("Origin")
        if origin and origin not in {f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"}:
            return self.send_json(403, {"error": "不允许跨站调用。"})
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            return self.send_json(415, {"error": "仅支持 JSON 请求。"})
        cfg = config()
        if not cfg["key"] or not cfg["model"]:
            return self.send_json(503, {"error": "请配置 AI_API_KEY 和 AI_MODEL。"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_REQUEST:
                return self.send_json(413, {"error": "请求过大或为空。"})
            data = json.loads(self.rfile.read(length))
            messages = data.get("messages")
            if not valid_messages(messages):
                return self.send_json(400, {"error": "消息格式无效。"})
            endpoint = cfg["base"] + "/chat/completions"
            if urlparse(endpoint).scheme not in ("https", "http"):
                return self.send_json(500, {"error": "AI_BASE_URL 配置无效。"})
            payload = json.dumps({"model": cfg["model"], "messages": messages}).encode()
            request = urllib.request.Request(endpoint, data=payload, headers={
                "Authorization": "Bearer " + cfg["key"],
                "Content-Type": "application/json"
            }, method="POST")
            with urllib.request.urlopen(request, timeout=90) as resp:
                result = json.loads(resp.read(2 * 1024 * 1024))
            answer = result["choices"][0]["message"]["content"]
            if not isinstance(answer, str):
                raise ValueError("Non-text response")
            self.send_json(200, {"text": answer})
        except urllib.error.HTTPError as exc:
            self.send_json(502, {"error": f"AI 服务返回 HTTP {exc.code}，请检查模型配置及额度。"})
        except (urllib.error.URLError, TimeoutError):
            self.send_json(502, {"error": "无法连接 AI 服务，请检查网络和地址。"})
        except Exception:
            self.send_json(400, {"error": "请求或模型响应格式不兼容。"})


if __name__ == "__main__":
    print(f"Enterprise AI Ops Lab: http://127.0.0.1:{PORT}")
    print("AI enabled:", bool(config()["key"] and config()["model"]))
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
