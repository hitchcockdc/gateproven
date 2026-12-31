"""The same lab behind a second gateway, agentgateway, using only its own settings."""

import hashlib
import json
import os
import platform
import socket
import urllib.request
from pathlib import Path

import yaml

from gateproven.policy import load

from .apps import PRICE_IN, PRICE_OUT
from .gateway import ROOT, Gateway

VERSION = "1.9.0"
DOWNLOAD = f"https://github.com/agentgateway/agentgateway/releases/download/v{VERSION}/agentgateway-"
# Recorded from the project's release page, so a changed file is refused.
SHA256 = {
    "linux-amd64": "7116cbf0095f142ed3c614aea80fb6738c917097038282fc30b0e30654d7c72c",
    "linux-arm64": "7eeb2ae5cd373e01a01decff8372191011cecbde9134b63325a43246b6a42a8a",
    "darwin-arm64": "23b1e6a07c984ab6f1b3dd1ddc51fd14083998b9c08f36c059225e57f457ca2a",
}
NOT_PLANTED = {"slow-gateway"}      # its LLM settings have no way to add a delay
PATTERNS = {
    "email": r"[\w.+-]+@[\w-]+\.[\w.-]+",
    # Needs the leading +. This gateway searches the whole message, and dates would match without it.
    "phone": r"\+\d[\d ()-]{8,}\d",
}
APPROVED_REPLY = "default(llm.toolCalls, []).all(t, t.name in apiKey.tools)"


def program():
    """Return the pinned program, downloading it the first time."""
    system = {"Linux": "linux", "Darwin": "darwin"}.get(platform.system())
    machine = {"x86_64": "amd64", "amd64": "amd64", "aarch64": "arm64", "arm64": "arm64"}.get(platform.machine())
    name = f"{system}-{machine}"
    if name not in SHA256:
        raise RuntimeError(f"agentgateway {VERSION} has no download for this computer")
    path = ROOT / ".tools" / f"agentgateway-{VERSION}-{name}"
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != SHA256[name]:
        print("  Downloading agentgateway, about 100 MB. This happens once.", flush=True)
        path.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen(DOWNLOAD + name, timeout=300) as reply:
            data = reply.read()
        if hashlib.sha256(data).hexdigest() != SHA256[name]:
            raise RuntimeError("the agentgateway download does not match its recorded fingerprint")
        path.write_bytes(data)
    path.chmod(0o755)
    return path


class AgentGateway(Gateway):
    ready_path = "/v1/models"
    recovery_seconds = 1.2      # a little longer than the eviction set below

    def __init__(self, folder, policy_paths, keys, provider_key, providers, models, fallbacks, fault="healthy",
                 wrong_sites=None, port=None):
        self.folder = Path(folder).resolve()
        self.folder.mkdir(parents=True, exist_ok=True)
        self.program = program()
        shared = {name: rest for entry in fallbacks for name, rest in entry.items()}
        entries, virtual = [], []
        most_backups = 0
        self.tools = {}
        for policy in map(load, policy_paths):
            self.tools[policy.app] = policy.data["tools"]
            chain = policy.allowed_models
            if fault == "leaky-fallback":
                chain = [*chain, *(name for name in shared[chain[0]] if name not in chain)]
            most_backups = max(most_backups, len(chain) - 1)
            targets = []
            for priority, name in enumerate(chain):
                company, model = name.split("/")
                places = [(name, providers[company], model)]
                if fault == "wrong-region" and company in wrong_sites:
                    places.append((f"{name}-elsewhere", wrong_sites[company], model))
                if fault == "swapped-model":
                    places.append((f"{name}-swapped", providers[company], "model-tiny"))
                for label, site, model in places:
                    label = f"{policy.app}/{label}/internal"
                    entries.append(self._entry(label, site, model, provider_key, policy, fault))
                    targets.append({"model": label, "priority": priority})
            virtual.append({"name": self.model(policy.app, chain[0]), "routing": {"failover": {"targets": targets}}})
        prices = {"rates": {"input": str(PRICE_IN), "output": str(PRICE_OUT)}}
        rules = [{"require": "!has(llmRequest.functions) && !default(llmRequest.stream, false)"}]
        policies = {
            "apiKey": {"mode": "strict", "keys": [
                {"key": key, "metadata": {"name": key, "app": entry["app"], "tools": self.tools[entry["app"]]},
                 "allowedModels": [f"{entry['app']}/*"],
                 "budgets": [{"name": "spending", "limit": {"unit": "USD", "amount": entry["limit_usd"]},
                              "onBudgetExceeded": "Audit" if fault == "no-spending-limit" else "Block"}]}
                for key, entry in keys.items()]},
            # A short pause lets the failed provider be set aside before the next try.
            "retry": {"attempts": 3 if fault == "retry-storm" else most_backups, "backoff": "20ms", "codes": [503]},
        }
        if fault != "open-tools":
            rules.append({"require": "default(llmRequest.tools, []).all(t, t.function.name in apiKey.tools)"})
            policies["transformations"] = {"response": {
                "body": f'{APPROVED_REPLY} ? response.body : "tool not approved"'}}
        policies["authorization"] = {"rules": rules}
        self.settings = {
            "config": {"enableIpv6": False, "database": {"url": "sqlite::memory:"}, "modelCatalog": [
                {"inline": {"providers": {"lab": {"models": {
                    name: prices for name in ("model-large", "model-small", "model-tiny")}}}}}]},
            "llm": {"models": entries, "virtualModels": virtual, "policies": policies},
        }
        names = {site.url: site.name for site in [*providers.values(), *(wrong_sites or {}).values()]}
        text = json.dumps(self.settings, sort_keys=True)
        for url, name in names.items():
            text = text.replace(url, name)      # addresses change on every run
        self.setup = f"agentgateway {VERSION}, settings {hashlib.sha256(text.encode()).hexdigest()[:12]}"
        self.config = self.folder / "config.yaml"
        self.env = {"PATH": os.environ["PATH"], "HOME": str(self.folder)}
        self.process = None
        self.fixed_port = port
        self._choose_port()

    @staticmethod
    def _entry(label, site, model, provider_key, policy, fault):
        entry = {
            "name": label, "visibility": "internal",
            "provider": {"custom": {"formats": [{"type": "completions"}], "providerOverride": "lab"}},
            "params": {"model": model, "baseUrl": site.url, "apiKey": provider_key},
            "health": {"eviction": {"duration": "1s", "consecutiveFailures": 1}},
        }
        if policy.data["mask"] and fault != "unmasked-data":
            entry["guardrails"] = {"request": [{"regex": {"action": "mask", "rules": [
                {"pattern": PATTERNS[kind]} for kind in policy.data["mask"]]}}]}
        return entry

    def model(self, app, name):
        """Each app has its own name for a model, because this gateway checks keys against that name only."""
        return f"{app}/{name}"

    def command(self):
        sockets = [socket.create_server(("127.0.0.1", 0)) for _ in range(3)]
        admin, ready, stats = (f"127.0.0.1:{s.getsockname()[1]}" for s in sockets)
        for sock in sockets:
            sock.close()
        settings = self.settings | {
            "config": self.settings["config"] | {"adminAddr": admin, "readinessAddr": ready, "statsAddr": stats},
            "gateways": {"default": {"port": self.port, "bindAddress": "127.0.0.1"}},
        }
        self.config.write_text(yaml.safe_dump(settings, sort_keys=False))
        return [str(self.program), "-f", str(self.config)]
