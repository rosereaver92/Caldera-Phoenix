"""Replay the public Phoenix 3 data checks offline. No generated code is executed."""

import argparse
import csv
import hashlib
import json
import math
import random
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
CASES = "123"
LINKS = [f"H{i}" for i in range(1, 7)]
FIELDS = (
    [f"K{i}" for i in range(1, 8)] + LINKS + [f"P{i}" for i in range(1, 6)] + ["MODULE"]
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Repeated JSON key")
    return obj


def load(name):
    return json.loads(name.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def rows(name):
    with (HERE / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def encode(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf8")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def archive(case, item):
    """Recreate deterministic filler around the exact task blocks in study.json."""
    rng = random.Random(item["seed"] + 2297)
    # Consume the draws for plants, codes, source IDs, locations, colors and letters.
    for pool, draws in [(18, 8), (900000, 14), (900, 14), (80, 8), (5, 2), (19, 3)]:
        rng.sample(range(pool), draws)
    place, parcel, role, document = {
        "1": ("museum", "parcel", "visitor", "print"),
        "2": ("orchard", "batch", "supplier", "cargo"),
        "3": ("garden", "crate", "crew", "plan"),
    }[case]
    adjectives = [
        "rough",
        "plain",
        "large",
        "small",
        "extra",
        "smooth",
        "single",
        "muted",
        "bright",
        "clear",
        "warm",
        "standard",
        "distant",
        "narrow",
    ]
    materials = [
        "glass",
        "wood",
        "metal",
        "linen",
        "cotton",
        "plastic",
        "leather",
        "clay",
        "steel",
        "gold",
        "paper",
    ]
    nouns = [
        "carts",
        "pens",
        "chairs",
        "boxes",
        "pins",
        "ribbons",
        "cups",
        "bags",
        "lamps",
        "tiles",
        "brooms",
        "drums",
        "jars",
    ]
    stock = []
    for _ in range(1200):
        stuff = f"{rng.choice(adjectives)} {rng.choice(materials)} {rng.choice(nouns)}"
        x, y = rng.randint(10, 999), rng.randint(100, 999)
        stock.append(
            rng.choice(
                [
                    f"Record {x}. The {place} received {y} {stuff}.",
                    f"Audit {y} logged {x} {stuff} in the {parcel} inventory.",
                    f"Entry {x} for {role} {y} covers {stuff}. No action needed.",
                    f"Keep the {document} for {x} {stuff} on record {y}.",
                ]
            )
            + "\n"
        )
    chunks = [item["intro"]]
    require(len(item["blocks"]) == 8, "Expected seven placements and a task block")
    for n, block in item["blocks"]:
        require(type(n) is int and 0 < n < 70000, "Bad filler count")
        chunks.extend(rng.choice(stock) for _ in range(n))
        rng.choice(
            stock
        )  # The next sampled line did not fit the original token budget.
        chunks.append(block)
    return "".join(chunks).encode("utf8")


def misses(reply, expected):
    require(set(expected) == set(FIELDS), "Unexpected answer key")
    require(isinstance(reply, dict), "Expected a JSON object")
    bad = [k for k in FIELDS if reply.get(k) != expected[k]]
    if set(reply) != set(FIELDS) or not all(isinstance(v, str) for v in reply.values()):
        bad.append("format")
    return bad


def verify_main(study, prompts):
    records = rows("runs.csv")
    require(
        [r["exam"] + r["arm"] for r in records] == ["1A", "1B", "2B", "2A", "3A", "3B"],
        "Expected AB/BA/AB",
    )
    require(len({sha(raw) for raw in prompts.values()}) == 3, "Duplicate input")
    common = study["common"]
    require(
        common["max-context"] == 1048576 and common["kv"] == "nvfp4", "Context settings"
    )
    require(
        study["decode"]
        == {
            "temperature": 0,
            "reasoning_effort": "none",
            "max_tokens": 2048,
            "stream": True,
        },
        "Decode setup",
    )
    for i, r in enumerate(records, 1):
        case, arm = r["exam"], r["arm"]
        item = study["exams"][case]
        profile = study["engine"][arm]
        where = f"Exam {case} {arm}"
        cap, budget, chunk = (8192, 0.5, 8192) if arm == "A" else (16384, 1.0, 14336)
        require(
            profile["prefill"] == f"auto:{cap}"
            and profile["expert_budget_gib"] == budget
            and int(r["chunk"]) == chunk,
            where + " profile",
        )
        require(
            int(r["order"]) == i and int(r["context"]) == common["max-context"],
            where + " order or context",
        )
        n, m = int(r["input_tokens"]), int(r["output_tokens"])
        require(
            n >= 1_000_000
            and n + 2048 <= 1048576
            and int(r["reused_tokens"]) == 0
            and 0 < m <= 2048,
            where + " token accounting",
        )
        require(
            r["prompt_sha256"] == sha(prompts[case])
            and r["reply_sha256"] == sha(encode(item["reply"])),
            where + " digest",
        )
        bad = misses(item["reply"], item["expected"])
        require(
            r["misses"].split() == bad and int(r["checks_passed"]) == 20 - len(bad),
            where + " score",
        )
        ttft, wall, read, write = (
            float(r[k]) for k in ("first_token_s", "total_s", "read_ms", "write_ms")
        )
        require(
            0 < float(r["load_s"]) < 200
            and 0 < ttft <= wall
            and math.isfinite(wall)
            and min(read, write) > 0,
            where + " timing",
        )
        require(
            read <= 1000 * ttft + 25 and read + write <= 1000 * wall + 25,
            where + " clocks",
        )
        require(
            abs(n * 1000 / read - float(r["read_tps"])) < 0.06
            and abs(m * 1000 / write - float(r["write_tps"])) < 0.06,
            where + " rates",
        )
        if i % 2 == 0:
            require(
                all(
                    r[k] == records[i - 2][k]
                    for k in (
                        "input_tokens",
                        "output_tokens",
                        "prompt_sha256",
                        "reply_sha256",
                        "checks_passed",
                    )
                ),
                where + " pair",
            )
    medians = []
    for arm in "AB":
        subset = [r for r in records if r["arm"] == arm]
        elapsed = median(float(r["total_s"]) for r in subset)
        score = sum(int(r["checks_passed"]) for r in subset)
        qualified = sum(
            int(r["checks_passed"]) == 20 and float(r["total_s"]) < 600 for r in subset
        )
        medians.append(elapsed)
        require(score == 56 and qualified == 0, "Summary changed")
        print(
            f"{arm}   {elapsed:.3f} s median, {score}/60 checks, {qualified}/3 qualified"
        )
    require(medians == [960.312, 746.75], "Unexpected medians")
    print(
        f"{(1 - medians[1] / medians[0]) * 100:.1f}% lower median request time, all three pairs match"
    )


def verify_followups(study):
    records = rows("followups.csv")
    for mode, total in (("cited-lines", 17), ("all-lines", 18)):
        selected = [r for r in records if r["method"] == mode]
        require(
            len(records) == 6 and [r["exam"] for r in selected] == list(CASES),
            "Follow-up coverage",
        )
        start = end = 0
        for r in selected:
            case = study["exams"][r["exam"]]
            reply = case["followups"][mode]
            require(set(reply) == set(LINKS), "Expected six linked questions")
            first = sum(case["reply"][k] == case["expected"][k] for k in LINKS)
            last = sum(reply[k] == case["expected"][k] for k in LINKS)
            require(
                first == int(r["before"]) and last == int(r["after"]), "Follow-up score"
            )
            require(
                int(r["reused_tokens"]) == 0
                and int(r["input_tokens"]) > 0
                and int(r["output_tokens"]) > 0,
                "Follow-up usage",
            )
            for field in ("session_load_s", "extraction_s", "request_s"):
                require(0 < float(r[field]) < 600, "Follow-up timing")
            start += first
            end += last
        require(start == 14 and end == total, "Follow-up total")
        print(f"{mode}   {start}/18 -> {end}/18, separate follow-up")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--export",
        type=Path,
        metavar="NEW_DIRECTORY",
        help="Export UTF-8 documents and, separately, public replies and references",
    )
    group.add_argument(
        "--score",
        nargs=2,
        metavar=("EXAM", "FILE"),
        help="Compare one JSON answer to the exact reference strings",
    )
    args = parser.parse_args()
    study = load(HERE / "study.json")
    cases = study["exams"]
    prompts = {i: archive(i, cases[i]) for i in CASES}
    verify_main(study, prompts)
    verify_followups(study)
    if args.export:
        args.export.mkdir(exist_ok=False)
        for i in CASES:
            (args.export / f"exam{i}.txt").write_bytes(prompts[i])
            (args.export / f"first{i}.json").write_bytes(encode(cases[i]["reply"]))
            (args.export / f"reference{i}.json").write_bytes(
                encode({h: cases[i]["expected"][h] for h in LINKS})
            )
        print(
            "Wrote three prompts, three replies and three sets of linked-question references."
        )
    if args.score:
        i, path = args.score
        require(i in CASES, "EXAM must be 1, 2 or 3")
        missed = misses(load(Path(path)), cases[i]["expected"])
        print(
            f"Supplied exam {i} answer   {20 - len(missed)}/20   missed {', '.join(missed) or 'nothing'}"
        )


if __name__ == "__main__":
    main()
