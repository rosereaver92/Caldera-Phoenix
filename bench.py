"""Run synthetic comparisons against an already running Phoenix worker on Windows."""

import argparse
import contextlib
import hashlib
import http.client
import importlib.util
import itertools
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fixtures

HOST, PORT = "127.0.0.1", 28746
MODEL = "qwen4-35b-a3b-stq"
SMOKE = "What is 137 plus 86? Respond with the number only."
PAIRED = "Write only this Python statement 48 times, replacing i with consecutive integers from 1 through 48, one per line: x_i = i. Example first line x_1 = 1. No markup."
EXPECTED = "\n".join(f"x_{i}={i}" for i in range(1, 49))
LIMITS = {"smoke": 48, "facts": 1536, "paired": 640, "long": 2048}


def exact_answer(kind, answer):
    if kind == "paired":
        return re.sub(r" *=[ ]*", "=", answer.strip()) == EXPECTED
    return answer.strip() == "223"


class Invalid(Exception):
    """Only literal, shareable messages go here."""


def require(condition, message):
    if not condition:
        raise Invalid(message)


def launcher():
    path = HERE / "phoenix.py"
    if path.is_file():
        spec = importlib.util.spec_from_file_location("phoenix", path)
        if spec and spec.loader:
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
    raise Invalid("Phoenix launcher is missing.")


class Local:
    def __init__(self, phoenix, proc, configured):
        self.phoenix = phoenix
        self.proc = proc
        self.configured = configured

    @contextlib.contextmanager
    def request(self, path, data=None, auth=False):
        conn = http.client.HTTPConnection(HOST, PORT, timeout=5)
        try:
            conn.connect()
            conn.auto_open = 0  # Never reconnect with credentials to another listener.
            sock = conn.sock
            if sock is None:
                raise Invalid("No connection.")
            client = sock.getsockname()
            require(sock.getpeername() == (HOST, PORT), "Unexpected peer.")
            # Check the connected socket, not just the listener, before reading the key.
            for _ in range(5):
                if self.proc.is_running() and any(
                    row.status == "ESTABLISHED"
                    and row.laddr == (HOST, PORT)
                    and row.raddr == client
                    for row in self.proc.net_connections(kind="tcp")
                ):
                    break
                time.sleep(0.04)
            else:
                raise Invalid("Could not verify the Phoenix connection.")
            headers = {"Content-Type": "application/json"}
            if auth:
                token = self.phoenix.KEY.read_text(encoding="ascii").strip()
                require(token and token.isprintable(), "Invalid local key.")
                headers["Authorization"] = "Bearer " + token
            if data is not None:
                sock.settimeout(3900)
            start = time.monotonic()
            conn.request("POST" if data is not None else "GET", path, data, headers)
            yield conn.getresponse(), start
        finally:
            conn.close()

    def verify(self):
        with self.request("/health") as (r, _):
            require(r.status == 200, "Server is not ready.")
            meta = json.loads(r.read(65536))
            require(
                meta.get("service") == "basalt"
                and meta.get("api_key") is True
                and meta.get("loaded") is True
                and meta.get("model") == MODEL
                and meta.get("max_context") == self.configured,
                "Server identity, authentication or context mismatch.",
            )
        with self.request("/v1/models") as (r, _):
            require(r.status == 401, "Expected anonymous access to be denied.")
        with self.request("/v1/models", auth=True) as (r, _):
            require(r.status == 200, "Authentication failed.")
            ids = [m.get("id") for m in json.loads(r.read(65536))["data"]]
            require(ids == [MODEL], "Expected a single matching model.")

    def call(self, kind, text, key=None):
        limit = LIMITS[kind]
        data = json.dumps(
            {
                "model": MODEL,
                "messages": [{"role": "user", "content": text}],
                "temperature": 0,
                "reasoning_effort": "none",
                "max_tokens": limit,
                "stream": True,
                "stream_options": {"include_usage": True},
            }
        )
        with self.request("/v1/chat/completions", data, auth=True) as (r, start):
            require(r.status == 200, "Completion request failed.")
            answer, events, finish, usage = stream(r, start)
        gaps = sorted(b - a for a, b in itertools.pairwise(events)) or [0]
        elapsed = time.monotonic() - start
        prompt = usage.get("prompt_tokens")
        completion = usage.get("completion_tokens")
        cached = usage.get("prompt_tokens_details", {}).get("cached_tokens")
        require(
            type(prompt) is int
            and type(completion) is int
            and 0 < completion <= limit
            and prompt > 0
            and prompt + completion <= self.configured
            and usage.get("total_tokens", prompt + completion) == prompt + completion
            and (cached is None or type(cached) is int and 0 <= cached <= prompt),
            "Missing or inconsistent token usage.",
        )
        rec = {
            "tag": kind,
            "prompt_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "usage": {
                "prompt_tokens": prompt,
                "completion_tokens": completion,
                "total_tokens": prompt + completion,
                "prompt_tokens_details": {"cached_tokens": cached},
            },
            "time": round(elapsed, 4),
            "ttft": round(events[0], 4) if events else None,
            "maxGap": round(max(gaps), 4),
            "p95Gap": round(gaps[int((len(gaps) - 1) * 0.95)], 4),
            "events": len(events),
            "finish": finish,
        }
        if key is None:
            rec["correct"] = exact_answer(kind, answer) and finish == "stop"
        else:
            rec["seed"] = key["seed"]
            rec["body_tokens"] = key["body_tokens"]
            if kind == "long":
                rec.update(tier=key["tier"], placements=key["placements"])
            scores = fixtures.score(key, answer, prompt, completion, finish)
            rec.update(scores=scores, nPass=sum(scores.values()))
        return rec


def stream(r, start):
    pieces, events = [], []
    finish, usage = None, {}
    size = 0
    while True:
        raw = r.readline(65537)
        size += len(raw)
        require(
            raw and len(raw) <= 65536 and size <= 16 * 1024 * 1024,
            "Truncated or oversized stream.",
        )
        if not raw.startswith(b"data:"):
            continue
        line = raw[5:].strip()
        if line == b"[DONE]":
            break
        evt = json.loads(line)
        require(not evt.get("error"), "Stream failed.")
        if evt.get("usage"):
            usage = evt["usage"]
        choices = evt.get("choices", [])
        require(len(choices) <= 1, "Unexpected choices.")
        for choice in choices:
            require(
                choice.get("index", 0) == 0 and finish is None, "Unexpected choice."
            )
            piece = choice.get("delta", {}).get("content") or ""
            if piece:
                events.append(time.monotonic() - start)
                pieces.append(piece)
            if choice.get("finish_reason"):
                finish = choice["finish_reason"]
    require(finish in ("stop", "length"), "Missing or unexpected finish reason.")
    return "".join(pieces), events, finish, usage


def execute(args, result):
    require(sys.platform == "win32", "Use Windows with the Phoenix worker running.")
    home, deps = args.home.resolve(), args.deps.resolve()
    require(
        (home / "src/serve/server.py").is_file() and (deps / "psutil").is_dir(),
        "Check --home and --deps.",
    )
    phoenix = launcher()
    sys.path.insert(0, str(deps))
    import psutil

    owned = phoenix.owned(psutil, home)
    require(owned, "No matching Phoenix worker. Use the launcher's Python interpreter.")
    proc, state = owned
    configured = state["settings"]["max-context"]
    require(
        type(configured) is int and 131072 <= configured <= 1048576,
        "Unexpected configured context.",
    )
    if "long" in args.tests:
        require(
            configured in fixtures.TIERS and args.tier <= configured,
            "Long test requires a supported context at least as large as its tier.",
        )
    server = Local(phoenix, proc, configured)
    server.verify()
    result["configured"] = configured
    calls = result["calls"]
    calls.append(server.call("smoke", SMOKE))
    require(calls[-1]["correct"], "Smoke test failed.")
    count = None
    for kind in args.tests:
        if kind == "paired":
            calls.append(server.call(kind, PAIRED))
            continue
        if count is None:
            count = fixtures.caldera_counter(
                home / "src", home / "models" / phoenix.PACK, deps
            )
        text, key = fixtures.make(
            kind,
            tier=args.tier or 131072,
            seed=args.seed,
            count=count,
            configured=configured,
        )
        calls.append(server.call(kind, text, key))


class Parser(argparse.ArgumentParser):
    def error(self, message):
        super().error("Invalid arguments. Use --help.")


def main(argv=None):
    cli = Parser(description=__doc__)
    cli.add_argument("tests", nargs="+", choices=("facts", "paired", "long"))
    cli.add_argument(
        "--home", type=Path, required=True, help="Trusted Caldera installation"
    )
    cli.add_argument(
        "--deps", type=Path, required=True, help="Trusted Caldera Python dependencies"
    )
    cli.add_argument(
        "--tier", type=int, choices=fixtures.TIERS, help="Required for long only"
    )
    cli.add_argument(
        "--seed", type=int, default=617, help="Synthetic fixture seed, default 617"
    )
    args = cli.parse_args(argv)
    if ("long" in args.tests) != (
        args.tier is not None
    ) or not 0 <= args.seed <= 2147483647:
        cli.error("invalid tier or seed")
    result = {"schema": 1, "calls": []}
    try:
        with (
            open(os.devnull, "w") as sink,
            contextlib.redirect_stdout(sink),
            contextlib.redirect_stderr(sink),
        ):
            execute(args, result)
        result["passed"] = all(
            call["correct"] if "correct" in call else all(call["scores"].values())
            for call in result["calls"]
        )
        status = 0 if result["passed"] else 1
    except KeyboardInterrupt:
        result["error"] = "Interrupted."
        status = 130
    except Invalid as exc:
        result["error"] = str(exc)
        status = 2
    except (Exception, SystemExit):  # noqa: BLE001 - diagnostics can include private data
        result["error"] = (
            "Benchmark unavailable. Check launcher status, dependencies and usage data."
        )
        status = 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return status


if __name__ == "__main__":
    sys.exit(main())
