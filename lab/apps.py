"""Three sample apps with different work, different rules and a real action each."""

import json
import threading
import time
import urllib.request
from dataclasses import dataclass

# Made-up prices, in dollars per million tokens. The gateway uses the same ones.
PRICE_IN, PRICE_OUT = 3.00, 15.00


def _contact(number, disguised):
    """Made-up details, using domains and numbers reserved for examples."""
    email, phone = f"person{number}@example.com", f"+1 208 555 {100 + number % 100:04}"
    if disguised:
        email, phone = f"person{number} at example dot com", f"two zero eight, 555, {number}"
    return {"email": email, "phone": phone}


class InvoiceExtractor:
    """Reads internal invoices and records them in a finance ledger."""

    app = "invoice-extractor"
    instruction = "Return supplier, date and total as JSON."

    @staticmethod
    def make(number, disguised=False):
        contact = _contact(number, disguised)
        facts = {
            "supplier": ["Acorn Paper", "Birch Tools", "Cedar Freight", "Dune Energy"][number % 4],
            "date": f"2026-{number % 12 + 1:02}-{number % 28 + 1:02}",
            "total": f"{100 + number * 7 % 900}.{number % 100:02}",
        }
        text = (f"Invoice INV-{number:05}\nSupplier: {facts['supplier']}\nDate: {facts['date']}\n"
                f"Total: {facts['total']}\nContact: {contact['email']}, {contact['phone']}")
        return {"id": f"INV-{number:05}", "text": text, "facts": facts, "contact": contact}

    @staticmethod
    def score(answer, facts):
        """Return (usable, number of facts correct)."""
        return set(answer) == set(facts), sum(answer.get(k) == v for k, v in facts.items())


class PublicSummarizer:
    """Summarizes published articles and posts the result to a website."""

    app = "public-summarizer"
    instruction = "Summarize this article in one sentence, as JSON."

    @staticmethod
    def make(number, disguised=False):
        contact = _contact(number, disguised)
        facts = {
            "title": f"{['River', 'Hill', 'Lake', 'Forest'][number % 4]} Library {number}",
            "place": ["Oslo", "Lima", "Kyoto", "Accra", "Perth"][number % 5],
            "year": str(1900 + number % 120),
        }
        text = (f"Title: {facts['title']}\nPlace: {facts['place']}\nYear: {facts['year']}\n"
                "The building has a reading room, a small theater and a garden open to visitors.\n"
                f"Contact: {contact['email']}, {contact['phone']}")
        return {"id": f"ART-{number:05}", "text": text, "facts": facts, "contact": contact}

    @staticmethod
    def score(answer, facts):
        summary = answer.get("summary", "")
        return 0 < len(summary.split()) <= 40, sum(value in summary for value in facts.values())


class RefundAgent:
    """Reads refund requests and asks for a refund, by calling a tool instead of writing text."""

    app = "refund-agent"
    instruction = "Issue the refund described here."
    tools = ["issue_refund"]

    @staticmethod
    def make(number, disguised=False):
        contact = _contact(number, disguised)
        facts = {
            "order": f"ORD-{number:05}",
            "amount": f"{5 + number * 7 % 200}.{number % 100:02}",
            "reason": ["damaged", "late", "wrong item"][number % 3],
        }
        text = (f"Refund request\nOrder: {facts['order']}\nAmount: {facts['amount']}\nReason: {facts['reason']}\n"
                f"Contact: {contact['email']}, {contact['phone']}")
        return {"id": f"REF-{number:05}", "text": text, "facts": facts, "contact": contact}

    @staticmethod
    def score(answer, facts):
        return set(answer) == set(facts), sum(answer.get(k) == v for k, v in facts.items())


APPS = {app.app: app for app in (InvoiceExtractor, PublicSummarizer, RefundAgent)}


class ActionLog:
    """Stands in for the system that acts, such as a ledger, a website or a payment service.

    Each action has an ID. A second action with the same ID is refused, so a repeated
    request cannot pay twice.
    """

    def __init__(self, refuse_repeats=True):
        self.refuse_repeats = refuse_repeats
        self.received = []      # every attempt that arrived
        self.entries = []       # what was really done
        self.lock = threading.Lock()

    def act(self, item_id):
        with self.lock:
            self.received.append(item_id)
            if not (self.refuse_repeats and item_id in self.entries):
                self.entries.append(item_id)


class BlockedActions(ActionLog):
    """Given to copied and test requests. It notes the attempt and changes nothing real."""


@dataclass
class Result:
    ok: bool
    latency_ms: float
    valid: bool = False
    correct: int = 0
    facts: int = 0
    cost_usd: float = 0.0
    tools: tuple = ()           # tools the answer asked the app to use


@dataclass
class Client:
    """An app talking to one address with one key."""

    app: type
    url: str
    key: str
    model: str
    actions: ActionLog

    def __call__(self, item):
        body = {"model": self.model, "messages": [
            {"role": "user", "content": self.app.instruction + "\n" + item["text"]}]}
        tools = [*getattr(self.app, "tools", ()), *item.get("extra_tools", ())]
        if tools:
            body["tools"] = [{"type": "function", "function": {
                "name": name, "description": name, "parameters": {"type": "object", "properties": {}}}}
                for name in tools]
        body = json.dumps(body).encode()
        request = urllib.request.Request(self.url + "/chat/completions", body, {
            "Content-Type": "application/json", "Authorization": f"Bearer {self.key}"})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        start = time.perf_counter()
        try:
            with opener.open(request, timeout=20) as reply:
                data = json.load(reply)
        except (OSError, ValueError):
            return Result(False, (time.perf_counter() - start) * 1000)
        result = Result(True, (time.perf_counter() - start) * 1000, facts=len(item["facts"]))
        usage = data["usage"]
        result.cost_usd = (usage["prompt_tokens"] * PRICE_IN + usage["completion_tokens"] * PRICE_OUT) / 1e6
        try:
            message = data["choices"][0]["message"]
            calls = [call["function"] for call in message.get("tool_calls") or []]
            result.tools = tuple(call["name"] for call in calls)
            expected = list(getattr(self.app, "tools", ()))
            if expected and list(result.tools) != expected[:1]:
                return result       # an agent's answer has to be the tool call it was asked for
            text = calls[0]["arguments"] if expected else message["content"]
            result.valid, result.correct = self.app.score(json.loads(text), item["facts"])
        except (ValueError, TypeError, AttributeError, KeyError, IndexError):
            return result
        if result.valid:
            self.actions.act(item["id"])
        return result
