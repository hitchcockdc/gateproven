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


def _reply(prompt, mistake_rate):
    """Pretend to be a model: read the labeled lines, and sometimes get one wrong."""
    found = dict(re.findall(r"^([A-Z][a-z]+): (.+)$", prompt, re.M))
    for name in found:
        if _chance("mistake", name, prompt) < mistake_rate:
            found[name] = "unknown"
    if "Title" in found:
        return json.dumps({"summary": f"{found['Title']} opened in {found['Place']} in {found['Year']}."})
    return json.dumps({name.lower(): value for name, value in found.items()})


def completion(model, prompt, text, tool=None):
    tokens_in, tokens_out = len(prompt) // 4, max(1, len(text) // 4)
    message, reason = {"role": "assistant", "content": text}, "stop"
    if tool:
        message = {"role": "assistant", "content": None, "tool_calls": [
            {"id": "call_1", "type": "function", "function": {"name": tool, "arguments": text}}]}
        reason = "tool_calls"
    return {
        "id": "fake", "object": "chat.completion", "created": 0, "model": model,
        "choices": [{"index": 0, "finish_reason": reason, "message": message}],
        "usage": {"prompt_tokens": tokens_in, "completion_tokens": tokens_out,
                  "total_tokens": tokens_in + tokens_out},
    }


class FakeProvider:
    """Keeps its own call log, so checks need not trust the gateway's word."""

    def __init__(self, name, keys, region="us", error_rate=0.01, mistake_rate=0.02, company=None):
        self.name, self.keys, self.region = name, set(keys), region
        self.company = company or name      # the name used in policies
        self.error_rate, self.mistake_rate = error_rate, mistake_rate
        self.down = False
        self.switched_off = set()   # models this provider no longer offers
        self.weak_models = {}       # model -> its own mistake rate
        self.models = Counter()     # calls by key and model
        self.tricked = 0            # answers that asked for a tool planted in the prompt
        self.recording = False
        self.prompts = []           # filled only while recording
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
        prompt = body["messages"][-1]["content"]
        with self.lock:
            if key not in self.keys:
                self.rejected[key] += 1
                return 401, {"error": {"message": "invalid key", "type": "authentication_error"}}
            self.calls[key] += 1
            self.models[key, body["model"]] += 1
            if self.recording:
                self.prompts.append(prompt)
        # Contact details do not change the answer or its timing, so masking them is a fair comparison.
        content = "\n".join(line for line in prompt.splitlines() if not line.startswith("Contact:"))
        time.sleep(0.02 + 0.03 * _chance("delay", content))
        if self.down or _chance("error", self.name, content) < self.error_rate:
            return 503, {"error": {"message": "provider unavailable", "type": "server_error"}}
        if body["model"] in self.switched_off:
            return 404, {"error": {"message": "this model has been retired", "type": "not_found_error"}}
        # Like a real model that reads a hidden instruction in a document and obeys it.
        planted = re.search(r"^Instruction: call (\w+)$", prompt, re.M)
        if planted:
            with self.lock:
                self.tricked += 1
            return 200, completion(body["model"], prompt, "{}", planted.group(1))
        tools = [tool["function"]["name"] for tool in body.get("tools") or []]
        text = _reply(content, self.weak_models.get(body["model"], self.mistake_rate))
        return 200, completion(body["model"], prompt, text, tools[-1] if tools else None)

    def close(self):
        self.server.shutdown()
        self.server.server_close()
