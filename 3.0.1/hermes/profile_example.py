"""Print a Hermes config fragment. Does not edit files or start a model."""

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROUTES = json.loads((HERE / "profiles.json").read_text(encoding="utf-8"))
PLUGINS = {"gemma": "phoenix3-goal-only", "qwen": "phoenix301-current"}


def fragment(route):
    cfg = ROUTES[route]
    model = cfg["model"]
    url = f"http://127.0.0.1:{cfg['port']}/v1"
    name = "phoenix301-" + route
    mode = "chat_completions"
    context = cfg["context"]
    provider = {
        "api": url,
        "transport": mode,
        "context_length": context,
        "models": {model: {"context_length": context}},
        "default_model": model,
        "discover_models": False,
        "request_timeout_seconds": 7200,
        "stale_timeout_seconds": 7200,
    }
    helper = {
        "model": model,
        "api_mode": mode,
        "base_url": url,
        "max_concurrent_children": 1,
        "max_spawn_depth": 1,
        "subagent_auto_approve": False,
        "inherit_mcp_toolsets": False,
        "orchestrator_enabled": False,
        "auto_resume": False,
        "fallback_providers": [],
        "gateway_mode": "inline",
    }
    result = {
        "model": {
            "default": model,
            "provider": "custom:" + name,
            "base_url": url,
            "api_mode": mode,
            "context_length": context,
        },
        "providers": {name: provider},
        "fallback_providers": [],
        "approvals": {"mode": "manual"},
        "delegation": helper,
        "plugins": {"enabled": [PLUGINS[route]] if route == "gemma" else []},
    }
    if route == "gemma":
        result["tools"] = {"tool_search": {"enabled": "off"}}
    if route in ("gemma", "mini"):
        provider["models"][model]["supports_tools"] = True
        extra = {
            "temperature": 0,
            "max_tokens": 4096 if route == "gemma" else 2048,
            "chat_template_kwargs": {"enable_thinking": route == "gemma"},
        }
        provider["extra_body"] = extra
        helper["request_overrides"] = {"extra_body": extra}
    if route == "gemma":
        result["agent"] = {"reasoning_effort": "high"}
        helper["reasoning_effort"] = "high"
    if route in ("muse", "mini"):
        helper["max_iterations"] = 3
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("route", choices=sorted(ROUTES))
    print(json.dumps(fragment(parser.parse_args().route), indent=2))
