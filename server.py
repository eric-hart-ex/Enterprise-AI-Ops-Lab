"""Local, zero-dependency static server and optional AI gateway.

Run: python server.py. The server binds to 127.0.0.1 only.
Set AI_PROVIDER=ollama for local AI, or AI_API_KEY and AI_MODEL for cloud AI.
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
    provider = os.getenv("AI_PROVIDER", "openai").strip().lower()
    local = provider == "ollama"
    try:
        timeout = max(5, min(1800, int(os.getenv("AI_TIMEOUT", "600" if local else "90"))))
    except ValueError:
        timeout = 600 if local else 90
    return {
        "provider": provider,
        "key": "" if local else os.getenv("AI_API_KEY", "").strip(),
        "model": os.getenv("AI_MODEL", "").strip() or ("qwen3.5:4b" if local else ""),
        "base": "http://127.0.0.1:11434" if local else os.getenv("AI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        "timeout": timeout,
    }


def open_ai(request, cfg, timeout=None):
    if cfg["provider"] == "ollama":
        # Never send local model data through a system HTTP proxy.
        return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
            request, timeout=timeout or cfg["timeout"])
    return urllib.request.urlopen(request, timeout=timeout or cfg["timeout"])


def ai_status(cfg):
    if cfg["provider"] != "ollama":
        return {"enabled": cfg["provider"] == "openai" and bool(cfg["key"] and cfg["model"])}
    status = {"enabled": False, "provider": "ollama", "model": cfg["model"]}
    try:
        with open_ai(cfg["base"] + "/api/tags", cfg, timeout=3) as resp:
            data = json.load(resp)
        names = {m.get("name") or m.get("model") for m in data["models"]}
        status["enabled"] = cfg["model"] in names
        status["detail"] = "本地模型已就绪" if status["enabled"] else "Ollama 未安装所选模型，请检查 ollama list。"
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        status["detail"] = "Ollama 服务未就绪，请先打开 Ollama 客户端。"
    return status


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
            self.send_json(200, ai_status(cfg))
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
        local = cfg["provider"] == "ollama"
        if cfg["provider"] not in ("openai", "ollama"):
            return self.send_json(503, {"error": "AI_PROVIDER 只能为 openai 或 ollama。"})
        if not local and (not cfg["key"] or not cfg["model"]):
            return self.send_json(503, {"error": "请配置 AI_API_KEY 和 AI_MODEL。"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_REQUEST:
                return self.send_json(413, {"error": "请求过大或为空。"})
            data = json.loads(self.rfile.read(length))
            messages = data.get("messages")
            if not valid_messages(messages):
                return self.send_json(400, {"error": "消息格式无效。"})
            endpoint = cfg["base"] + ("/api/chat" if local else "/chat/completions")
            if urlparse(endpoint).scheme not in ("https", "http"):
                return self.send_json(500, {"error": "AI_BASE_URL 配置无效。"})
            payload = {"model": cfg["model"], "messages": messages, "stream": False}
            headers = {"Content-Type": "application/json"}
            if local:
                payload.update({
                    "think": False,
                    "options": {"num_ctx": 4096, "num_predict": 1536}
                })
            else:
                headers["Authorization"] = "Bearer " + cfg["key"]
            request = urllib.request.Request(endpoint, data=json.dumps(payload).encode(),
                                             headers=headers, method="POST")
            with open_ai(request, cfg) as resp:
                result = json.loads(resp.read(2 * 1024 * 1024))
            answer = result["message"]["content"] if local else result["choices"][0]["message"]["content"]
            if not isinstance(answer, str) or not answer.strip():
                return self.send_json(502, {"error": "模型未返回正文。请缩短输入后重试。"})
            self.send_json(200, {"text": answer})
        except urllib.error.HTTPError as exc:
            self.send_json(502, {"error": f"Ollama 返回 HTTP {exc.code}，请检查模型是否已安装。" if local else f"AI 服务返回 HTTP {exc.code}，请检查模型配置及额度。"})
        except (urllib.error.URLError, TimeoutError):
            self.send_json(502, {"error": "本地模型连接失败或生成超时，请检查 Ollama 是否运行，并尝试缩短输入。" if local else "无法连接 AI 服务，请检查网络和地址。"})
        except Exception:
            self.send_json(400, {"error": "请求或模型响应格式不兼容。"})


if __name__ == "__main__":
    print(f"Enterprise AI Ops Lab: http://127.0.0.1:{PORT}")
    print("AI provider:", config()["provider"], "| model:", config()["model"] or "(offline)")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
