"""Start and stop a real LiteLLM gateway in front of the fake providers."""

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

ROOT = Path(__file__).resolve().parent.parent


class Gateway:
    def __init__(self, folder, policy_path, app_key, provider_key, providers, primary,
                 fallbacks, slow=False, leaky=False):
        self.folder = Path(folder).resolve()
        self.folder.mkdir(parents=True, exist_ok=True)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]
        self.url = f"http://127.0.0.1:{self.port}/v1"
        # LiteLLM loads plugins from the folder that holds its config.
        shutil.copy(ROOT / "lab" / "gateway_plugins.py", self.folder)
        config = {
            "model_list": [
                {"model_name": f"{provider.name}/model-large",
                 "litellm_params": {"model": "openai/model-large", "api_base": provider.url,
                                    "api_key": provider_key}}
                for provider in providers
            ],
            # Shared by every app, so it includes a provider this app may not use.
            "router_settings": {"fallbacks": [{primary: fallbacks}], "num_retries": 0,
                                "disable_cooldowns": True},
            "litellm_settings": {"telemetry": False, "num_retries": 0,
                                 "callbacks": ["gateway_plugins.slow_step"] if slow else []},
            "general_settings": {"custom_auth": "gateway_plugins.check_key",
                                 "custom_auth_run_common_checks": True,
                                 "enforce_fallback_model_access": not leaky},
        }
        self.config = self.folder / "config.yaml"
        self.config.write_text(yaml.safe_dump(config, sort_keys=False))
        # Only what the gateway needs: no keys from the machine running the lab.
        self.env = {
            "PATH": os.environ["PATH"], "HOME": str(self.folder), "PYTHONPATH": str(ROOT),
            "LAB_POLICY": str(Path(policy_path).resolve()), "LAB_APP_KEY": app_key,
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
