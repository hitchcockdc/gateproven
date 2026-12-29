"""Loaded by LiteLLM: gives each app only the models in its policy."""

import asyncio
import os

from litellm.integrations.custom_logger import CustomLogger
from litellm.proxy._types import UserAPIKeyAuth

from gateproven.policy import load

POLICY = load(os.environ["LAB_POLICY"])


async def check_key(request, api_key):
    if api_key != os.environ["LAB_APP_KEY"]:
        raise ValueError("unknown key")
    return UserAPIKeyAuth(api_key=api_key, key_alias=POLICY.app, models=POLICY.allowed_models)


class SlowStep(CustomLogger):
    """Stands in for a slow processing step. Used only by the slow-gateway scenario."""

    async def async_pre_call_hook(self, user_api_key_dict, cache, data, call_type):
        await asyncio.sleep(0.25)
        return data


slow_step = SlowStep()
