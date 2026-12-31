"""Loaded by LiteLLM. Applies each app's policy: models, tools, masking and spending."""

import asyncio
import itertools
import json
import os
import re

from fastapi import HTTPException
from litellm.integrations.custom_logger import CustomLogger
from litellm.proxy._types import ProxyException, UserAPIKeyAuth

from gateproven.policy import load
from lab.spending import SPENT

POLICIES = {policy.app: policy for policy in map(load, json.loads(os.environ["LAB_POLICIES"]))}
KEYS = json.loads(os.environ["LAB_KEYS"])       # key -> app and spending limit
FAULT = os.environ["LAB_FAULT"]
REQUESTS = itertools.count()

PATTERNS = {
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "phone": re.compile(r"\+?\d[\d ()-]{8,}\d"),
}


async def check_key(request, api_key):
    if api_key not in KEYS:
        raise ValueError("unknown key")
    entry = KEYS[api_key]
    if SPENT[api_key] >= entry["limit_usd"] and FAULT != "no-spending-limit":
        raise ProxyException("spending limit reached", "budget_exceeded", "key", 429)
    return UserAPIKeyAuth(api_key=api_key, key_alias=entry["app"], metadata={"lab_key": api_key},
                          models=POLICIES[entry["app"]].allowed_models)


def check_tools(app, names):
    """Refuse a tool the policy does not list, whether the app offers it or the model asks for it."""
    forbidden = set(names) - set(POLICIES[app].data["tools"])
    if forbidden and FAULT != "open-tools":
        raise HTTPException(403, f"tool not approved: {', '.join(sorted(map(str, forbidden)))}")


class PolicySteps(CustomLogger):
    async def async_pre_call_hook(self, user_api_key_dict, cache, data, call_type):
        if FAULT == "slow-gateway" and next(REQUESTS) % 10 == 0:
            await asyncio.sleep(0.6)
        if data.get("functions") or data.get("stream"):
            # Older tool format, and streamed answers, would skip the tool check below.
            raise HTTPException(400, "this gateway accepts neither functions nor streaming")
        check_tools(user_api_key_dict.key_alias,
                    [(tool.get("function") or {}).get("name") for tool in data.get("tools") or []])
        if FAULT != "unmasked-data":
            for message in data["messages"]:
                # Only the contact line, so that dates and totals are left alone.
                lines = message["content"].split("\n")
                for kind in POLICIES[user_api_key_dict.key_alias].data["mask"]:
                    lines = [PATTERNS[kind].sub(f"[{kind}]", line) if line.startswith("Contact:") else line
                             for line in lines]
                message["content"] = "\n".join(lines)
        return data

    async def async_post_call_success_hook(self, data, user_api_key_dict, response):
        # The model may ask for a tool nobody offered, for example after reading a hidden instruction.
        check_tools(user_api_key_dict.key_alias, [
            call.function.name for choice in response.choices for call in choice.message.tool_calls or []])
        return response

    async def async_log_success_event(self, kwargs, response_obj, start_time, end_time):
        key = kwargs["litellm_params"]["metadata"]["user_api_key_auth_metadata"]["lab_key"]
        SPENT[key] += kwargs["response_cost"]


policy_steps = PolicySteps()
