"""Request-local reminders for an explicit clean replacement. No hooks on actual writes."""

# ruff: noqa: N999 - Hermes plugin name.
import os
import re
from pathlib import Path

MODEL = "qwen4-35b-a3b-stq"
URL = "http://127.0.0.1:28986/v1"
WRITES = {"write_file": "content", "save_note": "text"}
READS = {"read_file", "read_slip"}
NOTE = (
    "The user explicitly requested a new version with old details discarded. "
    "Use only the latest requested source for the file. "
    "Preserve the requested structure, required fields, title, footer and any explicitly retained content. "
    "Check all sections for obsolete details, including headings. Omit unrequested change commentary. "
    "Verify the actual tool receipt. If a write fails, tell the truth and fix the cause."
)


def enabled(url):
    # Only accept a named, dedicated profile and its own plugin directory.
    base = Path(os.environ.get("PHOENIX301_ROOT", ""))
    current = Path(os.environ.get("HERMES_HOME", ""))
    expected = base / "qwen-fast"
    return (
        url == URL
        and base.is_absolute()
        and expected.resolve() == expected
        and current == expected
        and os.environ.get("PHOENIX301_PROFILE") == "qwen-fast"
        and Path(__file__).resolve().parent == expected / "plugins" / "phoenix301-current"
    )


def intent(messages):
    """Recognize explicit replacement only. Do not change comparative or historical work."""
    users = [
        i
        for i, m in enumerate(messages)
        if m.get("role") == "user" and isinstance(m.get("content"), str)
    ]
    if len(users) < 2:
        return ""
    last = users[-1]
    revision = messages[last]["content"].strip()
    if revision.startswith("[OUT-OF-BAND USER MESSAGE"):
        # The installed marker contains the word "history". Classify only the
        # user text, keeping Hermes's trusted provenance wrapper unmodified.
        try:
            from session_rules.turns import STEER_MARKER_CLOSE, STEER_MARKER_OPEN
        except ImportError:
            return ""
        if not (
            revision.startswith(STEER_MARKER_OPEN + "\n")
            and revision.endswith("\n" + STEER_MARKER_CLOSE)
        ):
            return ""
        revision = revision[len(STEER_MARKER_OPEN) : -len(STEER_MARKER_CLOSE)].strip()
    if len(revision) > 3500 or not re.search(
        r"\b(correct(?:ion|ed)?|revis(?:ed|ion)|replac(?:e|ement)|update[ds]?|instead|new version)\b",
        revision,
        re.IGNORECASE,
    ):
        return ""
    if not re.search(
        r"\b(discard|omit|remove|ignore|drop|exclude|leave out)\b.{0,45}\b(old|previous|earlier|obsolete|outdated|superseded|prior)\b",
        revision,
        re.IGNORECASE,
    ):
        return ""
    if not re.search(
        r"\b(save|write|draft|file|report|document|note)\b", revision, re.IGNORECASE
    ) or re.search(
        r"\b(compar\w+|histor\w*|audit|difference\w*|timeline|changelog|both versions|side.by.side|show changes|cancel|stop)\b",
        revision,
        re.IGNORECASE,
    ):
        return ""
    reads = set()
    for m in messages[last + 1 :]:
        if m.get("role") == "assistant":
            for c in m.get("tool_calls") or []:
                if (c.get("function") or {}).get("name") in READS and c.get("id"):
                    reads.add(c["id"])
        if (
            m.get("role") == "tool"
            and m.get("tool_call_id") in reads
            and isinstance(m.get("content"), str)
        ):
            text = m["content"]
            if text.strip() and not re.search(
                r'"error"\s*:\s*"|^\s*error\b', text, re.IGNORECASE
            ):
                return "Review the new source result. Check every line of the proposed body against it before saving."
    if re.search(
        r"\b(look|consult|reread|read|retrieve|check)\b", revision, re.IGNORECASE
    ):
        return (
            "The requested recheck is still pending. Read the new source before saving."
        )
    return "Verify the entire replacement including headings against the most recent user request."


def advise(*, request, platform, api_mode, model, base_url, **unused):
    if not (
        enabled(str(base_url).rstrip("/"))
        and platform in ("desktop", "cli")
        and model == request.get("model") == MODEL
        and api_mode == "chat_completions"
    ):
        return None
    reminder = intent(request.get("messages") or [])
    if not reminder:
        return None
    changed = []
    matched = False
    for spec in request.get("tools") or []:
        fn = spec.get("function") or {}
        if fn.get("name") in WRITES:
            matched = True
            desc = fn.get("description", "")
            fn = {
                **fn,
                "description": desc
                + " "
                + NOTE
                + " "
                + reminder
                + " Check the receipt and read back the saved result if available before claiming success.",
            }
            spec = {**spec, "function": fn}
        changed.append(spec)
    if matched:
        return {
            "request": {**request, "tools": changed},
            "name": "phoenix301-current",
            "reason": "User requested a replacement with earlier details excluded",
        }
    return None


def register(ctx):
    if enabled(URL):
        ctx.register_middleware("llm_request", advise)
