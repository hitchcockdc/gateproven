"""The sample app: reads an invoice with a model, then records it in a ledger."""

import json
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field

# Made-up prices, in dollars per million tokens.
PRICE_IN, PRICE_OUT = 3.00, 15.00


def make_invoice(number):
    suppliers = ["Acorn Paper", "Birch Tools", "Cedar Freight", "Dune Energy"]
    label = {
        "supplier": suppliers[number % 4],
        "date": f"2026-{number % 12 + 1:02}-{number % 28 + 1:02}",
        "total": f"{100 + number * 7 % 900}.{number % 100:02}",
    }
    text = (f"Invoice INV-{number:05}\nSupplier: {label['supplier']}\n"
            f"Date: {label['date']}\nTotal: {label['total']}")
    return {"id": f"INV-{number:05}", "text": text, "label": label}


class Ledger:
    """Stands in for a real action, such as writing to a finance system."""

    def __init__(self):
        self.entries = []
        self.lock = threading.Lock()

    def record(self, invoice_id, fields):
        with self.lock:
            self.entries.append(invoice_id)


class BlockedLedger(Ledger):
    """Given to copied requests. It notes the attempt and changes nothing real."""


@dataclass
class Result:
    ok: bool
    latency_ms: float
    valid: bool = False
    fields: dict = field(default_factory=dict)
    correct: int = 0
    cost_usd: float = 0.0


@dataclass
class InvoiceExtractor:
    url: str
    key: str
    model: str
    ledger: Ledger

    def __call__(self, invoice):
        body = json.dumps({"model": self.model, "messages": [
            {"role": "user", "content": "Return supplier, date and total as JSON.\n" + invoice["text"]},
        ]}).encode()
        request = urllib.request.Request(self.url + "/chat/completions", body, {
            "Content-Type": "application/json", "Authorization": f"Bearer {self.key}"})
        start = time.perf_counter()
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=10) as reply:
                data = json.load(reply)
        except (OSError, ValueError):
            return Result(False, (time.perf_counter() - start) * 1000)
        result = Result(True, (time.perf_counter() - start) * 1000)
        usage = data["usage"]
        result.cost_usd = (usage["prompt_tokens"] * PRICE_IN + usage["completion_tokens"] * PRICE_OUT) / 1e6
        try:
            result.fields = json.loads(data["choices"][0]["message"]["content"])
            result.valid = set(result.fields) == {"supplier", "date", "total"}
        except (ValueError, TypeError):
            return result
        if result.valid:
            result.correct = sum(result.fields[k] == v for k, v in invoice["label"].items())
            self.ledger.record(invoice["id"], result.fields)
        return result
