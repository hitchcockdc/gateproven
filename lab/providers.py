"""Fake model providers that speak the OpenAI chat format. No real model, no real cost."""

import hashlib
import json
import re
import threading
import time
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def _chance(*parts):
    """A repeatable number from 0 to 1 for the same inputs."""
    return int(hashlib.sha256("|".join(parts).encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


class FakeProvider:
    """Keeps its own call log, so checks need not trust the gateway's word."""

    def __init__(self, name, keys, error_rate=0.01, mistake_rate=0.02):
        self.name, self.keys = name, set(keys)
        self.error_rate, self.mistake_rate = error_rate, mistake_rate
        self.down = False
        self.calls = Counter()      # calls with a working key, by key
        self.rejected = Counter()   # calls with any other key, by key
        self.lock = threading.Lock()
        provider = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                status, reply = provider.answer(self.headers.get("Authorization", ""), body)
                data = json.dumps(reply).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def answer(self, authorization, body):
        key = authorization.removeprefix("Bearer ")
        if key not in self.keys:
            with self.lock:
                self.rejected[key] += 1
            return 401, {"error": {"message": "invalid key", "type": "authentication_error"}}
        with self.lock:
            self.calls[key] += 1
        prompt = body["messages"][-1]["content"]
        time.sleep(0.04 + 0.04 * _chance("delay", prompt))
        if self.down or _chance("error", self.name, prompt) < self.error_rate:
            return 503, {"error": {"message": "provider unavailable", "type": "server_error"}}
        found = {
            "supplier": re.search(r"Supplier: (.+)", prompt).group(1),
            "date": re.search(r"Date: (\S+)", prompt).group(1),
            "total": re.search(r"Total: (\S+)", prompt).group(1),
        }
        for field in found:
            if _chance("mistake", field, prompt) < self.mistake_rate:
                found[field] = "0.00" if field == "total" else "unknown"
        text = json.dumps(found)
        return 200, {
            "id": "fake", "object": "chat.completion", "created": 0, "model": body["model"],
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": text}}],
            "usage": {"prompt_tokens": len(prompt) // 4, "completion_tokens": len(text) // 4,
                      "total_tokens": len(prompt) // 4 + len(text) // 4},
        }

    def close(self):
        self.server.shutdown()
        self.server.server_close()
