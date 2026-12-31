"""Hermes request middleware for an explicitly staged, disposable Gemma profile."""
# ruff: noqa: N999 - the Hermes manifest supplies this plugin's hyphenated name

import os
from copy import deepcopy
from pathlib import Path

MODEL = "gemma-control"
URL = "http://127.0.0.1:28752/v1"
GOAL = {
    "name": "delegate_task",
    "description": "Ask one independent local helper to verify a fact. Wait for its result.",
    "parameters": {
        "type": "object",
        "properties": {
            "goal": {
                "type": "string",
                "description": "Name the source and what to check.",
            }
        },
        "required": ["goal"],
        "additionalProperties": False,
    },
}


def isolated():
    # Only accept a named, dedicated profile and its own plugin directory.
    base = Path(os.environ.get("PHOENIX301_ROOT", ""))
    current = Path(os.environ.get("HERMES_HOME", ""))
    expected = base / "gemma-plus"
    return (
        base.is_absolute()
        and expected.resolve() == expected
        and current == expected
        and os.environ.get("PHOENIX301_PROFILE") == "gemma-plus"
        and Path(__file__).resolve().parent == expected / "plugins" / "phoenix3-goal-only"
    )


def simplify(*, request, model, base_url, platform, api_mode, **unused):
    if not (
        isolated()
        and platform == "desktop"
        and model == MODEL
        and request.get("model") == MODEL
        and str(base_url).rstrip("/") == URL
        and api_mode == "chat_completions"
    ):
        return None
    tools = request.get("tools")
    if not isinstance(tools, list):
        return None
    matches = [
        i
        for i, tool in enumerate(tools)
        if isinstance(tool, dict)
        and tool.get("type") == "function"
        and (tool.get("function") or {}).get("name") == "delegate_task"
    ]
    if len(matches) != 1:
        return None
    updated = list(tools)
    index = matches[0]
    updated[index] = {**updated[index], "function": deepcopy(GOAL)}
    return {
        "request": {**request, "tools": updated},
        "name": "phoenix3-goal-only",
        "reason": "One joined helper in an isolated Gemma test",
    }


def register(ctx):
    if isolated():
        ctx.register_middleware("llm_request", simplify)
