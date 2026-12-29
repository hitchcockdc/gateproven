"""Start and stop a real LiteLLM gateway in front of the fake providers."""

import json
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import yaml

from .apps import PRICE_IN, PRICE_OUT

ROOT = Path(__file__).resolve().parent.parent


class Gateway:
    """One gateway shared by every app, as it would be in practice."""

    def __init__(self, folder, policy_paths, keys, provider_key, providers, models, fallbacks, fault="healthy", wrong_sites=None):
        self.folder = Path(folder).resolve()
        self.folder.mkdir(parents=True, exist_ok=True)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]
        self.url = f"http://127.0.0.1:{self.port}/v1"
        # LiteLLM loads plugins from the folder that holds its config.
        shutil.copy(ROOT / "lab" / "gateway_plugins.py", self.folder)
        # Even one retry per provider doubles the load. More would only make the lab slower.
        retries = 1 if fault == "retry-storm" else 0
        # Each model name can have several addresses. The gateway shares requests between them.
        addresses = [(name, providers[name.split("/")[0]]) for name in models]
        if fault == "wrong-region":
            addresses += [(name, wrong_sites[name.split("/")[0]]) for name in models
                          if name.split("/")[0] in wrong_sites]
        config = {
            "model_list": [
                {"model_name": name,
                 "litellm_params": {"model": "openai/" + name.split("/")[1], "api_key": provider_key,
                                    "api_base": site.url,
                                    "input_cost_per_token": PRICE_IN / 1e6,
                                    "output_cost_per_token": PRICE_OUT / 1e6}}
                for name, site in addresses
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
            "LITELLM_MASTER_KEY": "sk-" + secrets.token_hex(32),
        }
        self.process = None

    def start(self):
        command = [str(Path(sys.executable).with_name("litellm")), "--config", str(self.config),
                   "--host", "127.0.0.1", "--port", str(self.port)]
        with open(self.folder / "gateway.log", "a") as log:
            self.process = subprocess.Popen(command, env=self.env, cwd=self.folder, stdout=log,
                                            stderr=log, start_new_session=True)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for _ in range(240):
            if self.process.poll() is not None:
                break
            try:
                opener.open(f"http://127.0.0.1:{self.port}/health/liveliness", timeout=1)
                return
            except OSError:
                time.sleep(0.25)
        self.stop()
        raise RuntimeError(f"the gateway did not start; see {self.folder / 'gateway.log'}")

    def stop(self):
        if self.process and self.process.poll() is None:
            os.killpg(self.process.pid, signal.SIGTERM)
            try:
                self.process.wait(10)
            except subprocess.TimeoutExpired:
                os.killpg(self.process.pid, signal.SIGKILL)
                self.process.wait()
