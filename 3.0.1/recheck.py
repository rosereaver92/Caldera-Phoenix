"""Offline evidence reader. Requires Python 3.11 or newer, no engine or network."""

import hashlib
import json
import math
import statistics
import sys
import zlib
from pathlib import Path

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / "benchmarks"))
from verify import load, misses, require, unique


def digest(data):
    return hashlib.sha256(data).hexdigest()


def audit(data, prompt):
    require(
        data["context"] == 1048576
        and data["cache"] == "nvfp4"
        and len(data["pairs"]) == 3,
        "design",
    )
    require(
        type(data["prior_abort"]) is bool and type(data["speed_gate"]) is bool, "gate"
    )
    require(
        data["order"] in ([0, 1, 1, 0, 0, 1], [1, 0, 0, 1, 1, 0])
        and all(type(i) == int for i in data["order"]),
        "order",
    )
    require(
        data["weight_sha256"]
        == "68764eee99973f03d2e5a1a52f89d29207b8abf6f7c2b84c7f9f8319d48b8703"
        and type(data["spec"]) == int
        and data["spec"] == 8
        and data["drafter"] == "dflash2",
        "model and draft",
    )
    require(set(data["arms"]) == {"A", "B"}, "arms")
    a, b = data["arms"]["A"], data["arms"]["B"]
    require(
        a
        == {
            "variant": "stock",
            "binary": "362edd63f5524d289c0f580f57d35c8bcedecac4c1dceaa443ee10ead3c4732f",
            "cap": "auto:8192",
            "budget": 0.5,
            "share": "d",
        },
        "stock",
    )
    ids = {
        "compact": "4f6df774e36ffa935ed7fb3e155ce7241465c1426a3ae13ea8350e250b71f9a0",
        "grouptightprobe": "d55ea1b77f172b65ca418af3ddd1d5e2c81ed13442d4f07d1e1748acbffdff54",
    }
    require(
        set(b) == set(a)
        and b["variant"] in ids
        and b["binary"] == ids[b["variant"]]
        and b["cap"] == "auto:16384"
        and type(b["budget"]) in (int, float)
        and b["budget"] in (1, 1.5)
        and b["share"] == "d",
        "compact",
    )
    require(len({x["seed"] for x in data["pairs"]}) == 3, "distinct seeds")
    seen = set()
    results = {arm: [] for arm in "AB"}
    wins = lost = 0
    for n, pair in enumerate(data["pairs"], 1):
        require(
            type(pair["seed"]) == int and 100000000 <= pair["seed"] < 1000000000, "seed"
        )
        require(
            type(pair["body_tokens"]) == int
            and 1000000 <= pair["body_tokens"] < 1048576,
            "document length",
        )
        require(
            isinstance(pair["expected"], dict)
            and len(pair["expected"]) == 19
            and all(isinstance(v, str) and v for v in pair["expected"].values()),
            "answer key",
        )
        body = prompt(n)
        require(
            len(body) < 8 * 1024 * 1024
            and digest(body) == pair["sha256"]
            and pair["sha256"] not in seen,
            "document identity",
        )
        seen.add(pair["sha256"])
        require(pair["A"]["input"] == pair["B"]["input"], "unmatched prompt counts")
        for arm in "AB":
            r = pair[arm]
            require(
                all(
                    type(r[k]) == int
                    for k in ("input", "output", "time_ns", "reused", "score")
                ),
                "integer counters",
            )
            require(
                all(
                    type(r[k]) in (int, float) and math.isfinite(r[k]) and r[k] > 0
                    for k in (
                        "load_seconds",
                        "first_token_s",
                        "read_tps",
                        "reply_tps",
                        "read_ms",
                        "reply_ms",
                    )
                ),
                "finite timing",
            )
            require(
                r["input"] == pair["body_tokens"] + 23 and r["output"] <= 2048,
                "prompt template and generation limit",
            )
            require(r["first_token_s"] <= r["time_ns"] / 1e9 + 0.001, "first response")
            for k, u in [("read", "input"), ("reply", "output")]:
                require(
                    abs(r[k + "_tps"] - 1000 * r[u] / r[k + "_ms"]) < 0.11,
                    "recomputed rate",
                )
            require(
                r["input"] >= 1000000
                and r["reused"] == 0
                and 0 < r["output"] <= 1048576 - r["input"]
                and r["finish"] == "stop",
                "length or cache",
            )
            require(
                r["time_ns"] > 0
                and r["load_seconds"] > 0
                and r["read_tps"] > 0
                and r["reply_tps"] > 0,
                "timing",
            )
            require(digest(r["reply"].encode()) == r["sha256"], "answer hash")
            try:
                reply = json.loads(r["reply"], object_pairs_hook=unique)
            except (ValueError, TypeError, RecursionError):
                reply = {}
            bad = misses(reply if isinstance(reply, dict) else {}, pair["expected"])
            require(20 - len(bad) == r["score"], "answer score")
            results[arm].append((r["time_ns"], bad))
        a, b = results["A"][-1], results["B"][-1]
        wins += b[0] < a[0]
        lost += len(set(b[1]) - set(a[1]))
    med = {arm: statistics.median(t for t, _ in rows) for arm, rows in results.items()}
    gate = (
        wins >= 2
        and med["B"] * 100 <= 95 * med["A"]
        and not lost
        and not data["prior_abort"]
    )
    require(gate == data["speed_gate"], "pair gate")
    return results, med, {"pair_wins": wins, "newly_lost": lost, "speed_gate": gate}


def raw(i):
    inp = (D / f"paper{i}.zlib").read_bytes()
    z = zlib.decompressobj()
    body = z.decompress(inp, 8 * 1024 * 1024)
    require(z.eof and not z.unused_data, "unexpected compressed document")
    return body


if __name__ == "__main__":
    results, med, decision = audit(load(D / "study.json"), raw)
    for arm, rows in results.items():
        passed = sum(t < 600_000_000_000 and not fail for t, fail in rows)
        print(
            f"{arm}  {med[arm] / 1e9:.3f} s median   {60 - sum(len(bad) for _, bad in rows)}/60 checks   {passed}/3 strict passes"
        )
    print(decision)
    if len(sys.argv) == 3 and sys.argv[1] == "--export":
        out = Path(sys.argv[2])
        out.mkdir(exist_ok=False)
        for n in (1, 2, 3):
            (out / f"paper{n}.txt").write_bytes(raw(n))
    elif len(sys.argv) != 1:
        raise SystemExit("Optional: --export NEW_DIRECTORY")
