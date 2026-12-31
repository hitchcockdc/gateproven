"""Start and stop a real LiteLLM gateway in front of the fake providers."""

import hashlib
import json
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from importlib.metadata import version
from pathlib import Path

import yaml

from .apps import PRICE_IN, PRICE_OUT

ROOT = Path(__file__).resolve().parent.parent


class Gateway:
    """One LiteLLM gateway shared by every app, as it would be in practice."""

    ready_path = "/health/liveliness"
    recovery_seconds = 0        # how long a failed provider is set aside

    def __init__(self, folder, policy_paths, keys, provider_key, providers, models, fallbacks, fault="healthy", wrong_sites=None,
                 port=None):
        self.folder = Path(folder).resolve()
        self.folder.mkdir(parents=True, exist_ok=True)
        self.fixed_port = port
        self._choose_port()
        # LiteLLM loads plugins from the folder that holds its config.
        shutil.copy(ROOT / "lab" / "gateway_plugins.py", self.folder)
        # Even one retry per provider doubles the load. More would only make the lab slower.
        retries = 1 if fault == "retry-storm" else 0
        # Each model name can have several addresses. The gateway shares requests between them.
        addresses = [(name, name.split("/")[1], providers[name.split("/")[0]]) for name in models]
        if fault == "wrong-region":
            addresses += [(name, name.split("/")[1], wrong_sites[name.split("/")[0]]) for name in models
                          if name.split("/")[0] in wrong_sites]
        if fault == "swapped-model":
            addresses += [(name, "model-tiny", providers[name.split("/")[0]]) for name in models]
        config = {
            "model_list": [
                {"model_name": name,
                 "litellm_params": {"model": "openai/" + model, "api_key": provider_key,
                                    "api_base": site.url,
                                    "input_cost_per_token": PRICE_IN / 1e6,
                                    "output_cost_per_token": PRICE_OUT / 1e6}}
                for name, model, site in addresses
            ],
            # The lists cover every app's needs, so they name models that some apps may not use.
            "router_settings": {"fallbacks": fallbacks, "num_retries": retries, "disable_cooldowns": True},
            "litellm_settings": {"telemetry": False, "num_retries": retries,
                                 "callbacks": ["gateway_plugins.policy_steps"]},
            "general_settings": {"custom_auth": "gateway_plugins.check_key",
                                 "custom_auth_run_common_checks": True,
                                 "enforce_fallback_model_access": fault != "leaky-fallback"},
        }
        self.config = self.folder / "config.yaml"
        self.config.write_text(yaml.safe_dump(config, sort_keys=False))
        # Only what the gateway needs: no keys from the machine running the lab.
        self.env = {
            "PATH": os.environ["PATH"], "HOME": str(self.folder), "PYTHONPATH": str(ROOT),
            "LAB_POLICIES": json.dumps([str(Path(path).resolve()) for path in policy_paths]),
            "LAB_KEYS": json.dumps(keys), "LAB_FAULT": fault,
            "LITELLM_LOCAL_MODEL_COST_MAP": "True", "NO_PROXY": "127.0.0.1", "LITELLM_LOG": "ERROR",
            "LITELLM_OFFLINE_MODE": "true", "DISABLE_ADMIN_UI": "true",
            "LITELLM_MASTER_KEY": "sk-" + secrets.token_hex(32),
        }
        # Identifies this gateway for the reports. Addresses change on every run, so names stand in for them.
        settings = [config["router_settings"], config["general_settings"], config["litellm_settings"],
                    sorted((name, model, site.name) for name, model, site in addresses), fault,
                    (ROOT / "lab" / "gateway_plugins.py").read_text()]
        digest = hashlib.sha256(json.dumps(settings, sort_keys=True).encode()).hexdigest()[:12]
        self.setup = f"litellm {version('litellm')}, settings {digest}"
        self.process = None

    def _choose_port(self):
        with socket.socket() as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("127.0.0.1", self.fixed_port or 0))
            self.port = sock.getsockname()[1]
        self.url = f"http://127.0.0.1:{self.port}/v1"

    def start(self):
        """Start and wait until ready. Another program can take the port first, so try more than once."""
        for _ in range(3):
            if self._launch():
                return
            self.stop()
            self._choose_port()
        raise RuntimeError(f"the gateway did not start; see {self.folder / 'gateway.log'}")

    def command(self):
        return [str(Path(sys.executable).with_name("litellm")), "--config", str(self.config),
                "--host", "127.0.0.1", "--port", str(self.port)]

    def model(self, app, name):
        """What an app asks this gateway for, to get the named model."""
        return name

    def _launch(self):
        with open(self.folder / "gateway.log", "a") as log:
            self.process = subprocess.Popen(self.command(), env=self.env, cwd=self.folder, stdout=log,
                                            stderr=log, start_new_session=True)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for _ in range(240):
            if self.process.poll() is not None:
                break
            try:
                opener.open(f"http://127.0.0.1:{self.port}{self.ready_path}", timeout=1)
                return True
            except urllib.error.HTTPError as error:     # it is up, and asking for a key
                if error.code < 500:
                    return True
                time.sleep(0.25)
            except OSError:
                time.sleep(0.25)
        return False

    def stop(self):
        if self.process and self.process.poll() is None:
            os.killpg(self.process.pid, signal.SIGTERM)
            try:
                self.process.wait(10)
            except subprocess.TimeoutExpired:
                os.killpg(self.process.pid, signal.SIGKILL)
                self.process.wait()
