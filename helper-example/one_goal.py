"""Print a local example of narrowing the model-visible delegate_task declaration."""

import json
from copy import deepcopy

GOAL: dict = {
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


def simplify(tools: object) -> list | None:
    """Return a new tool list for exactly one helper declaration, otherwise None."""
    if not isinstance(tools, list):
        return None
    indices = [
        i
        for i, tool in enumerate(tools)
        if isinstance(tool, dict)
        and tool.get("type") == "function"
        and isinstance(tool.get("function"), dict)
        and tool["function"].get("name") == "delegate_task"
    ]
    if len(indices) != 1:
        return None
    updated = deepcopy(tools)
    updated[indices[0]]["function"] = deepcopy(GOAL)
    return updated


def example() -> list[dict]:
    """A fictional two-tool menu. Neither function is implemented here."""
    return [
        {"type": "function", "function": {"name": "read_slip"}},
        {
            "type": "function",
            "function": {
                "name": "delegate_task",
                "description": "Ask a helper to check a slip.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "goal": {"type": "string"},
                        "context": {"type": "string"},
                    },
                    "required": ["goal"],
                },
            },
        },
    ]


if __name__ == "__main__":
    original = example()
    print(json.dumps({"before": original, "after": simplify(original)}, indent=2))
