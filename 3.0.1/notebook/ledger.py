"""Local, append-only source notebook. No network, model, template evaluation or file links."""

import ctypes
import datetime as dt
import hashlib
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path


def sha(x):
    return hashlib.sha256(x).hexdigest()


def enc(x):
    return json.dumps(
        x, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf8")


def check(ok, why):
    if not ok:
        raise ValueError(why)


def pairs(items):
    check(len(dict(items)) == len(items), "duplicate field")
    return dict(items)


def rows(path):
    check(path.stat().st_size <= 64 * 1024**2, "input too large")
    raw = path.read_bytes()
    check(
        len(raw) <= 64 * 1024**2,
        "split input larger than 64 MiB into separate notebooks",
    )
    head = "0" * 64
    seen = set()
    for n, line in enumerate(raw.splitlines(keepends=True), 1):
        s = line.decode("utf-8-sig").rstrip("\r\n")
        check(0 < len(s) <= 16384, "invalid record length")
        d = json.loads(s, object_pairs_hook=pairs)
        required = {
            "source",
            "speaker",
            "date",
            "id",
            "topic",
            "kind",
            "value",
            "quote",
        }
        optional = {"replaces", "version", "confidence", "role"}
        check(
            type(d) == dict and required <= d.keys() <= required | optional,
            "unknown or absent field",
        )
        check(
            all(
                type(d[k]) == str and d[k].strip() and "\x00" not in d[k]
                for k in d
                if k != "version"
            ),
            "invalid text",
        )
        check(
            all(
                re.fullmatch(r"[a-zA-Z0-9._-]{1,80}", d[k])
                for k in ("id", "replaces")
                if k in d
            ),
            "bad identifier",
        )
        check(d["id"] not in seen, "duplicate id")
        seen.add(d["id"])
        check(d["value"] in d["quote"], "value missing from supplied quote")
        check(
            d["kind"]
            in (
                "confirmed",
                "correction",
                "opinion",
                "plan",
                "hypothesis",
                "rejected",
                "accepted",
                "intent",
            ),
            "unknown claim type",
        )
        check(
            d.get("role", "reported") in ("reported", "owner", "reviewer"), "bad role"
        )
        check(
            d.get("confidence", "unknown") in ("low", "medium", "high", "unknown"),
            "bad confidence",
        )
        check(
            ("replaces" in d) == (d["kind"] == "correction"),
            "explicit correction link required",
        )
        check(
            ("version" in d) == (d["kind"] in ("accepted", "rejected")),
            "unexpected or missing version",
        )
        if "version" in d:
            check(type(d["version"]) == int and d["version"] >= 0, "bad version")
        t = dt.datetime.fromisoformat(d["date"])
        check(t.tzinfo is not None, "include timezone")
        head = sha(head.encode() + line)
        yield dict(
            d,
            line=n,
            previous_lines_and_this=head,
            utc=t.astimezone(dt.UTC).isoformat(),
            confidence=d.get("confidence", "unknown"),
            role=d.get("role", "reported"),
            source_line=s,
        )


def reduce_claims(events, owners):
    # Roles printed in the input never grant authority on their own.
    sources = defaultdict(list)
    for x in events:
        sources[x["topic"]].append(x)
    report = {}
    for topic, history in sources.items():
        rows = {x["id"]: x for x in history}
        active = {}
        removed = set()
        pending = []
        versioned = []
        approved = owners.get(topic, [])
        for i, x in rows.items():
            if x["kind"] not in ("correction", "confirmed", "accepted"):
                continue
            if [x["source"], x["speaker"]] not in approved or x["confidence"] == "low":
                pending.append([i, "unverified source or weak evidence"])
                continue
            active[i] = x
            if x["kind"] == "accepted":
                versioned.append(x)
        broken = []
        for i, x in active.items():
            if x["kind"] != "correction":
                continue
            v = x
            path = set()
            while "replaces" in v:
                j = v["replaces"]
                if j in path or j not in active or v["utc"] < active[j]["utc"]:
                    broken.append(
                        [i, "missing, unapproved, cyclic or inconsistent link"]
                    )
                    break
                path.add(j)
                v = active[j]
            else:
                removed.update(path)
        if versioned:
            mx = max(x["version"] for x in versioned)
            removed.update(x["id"] for x in versioned if x["version"] < mx)
        candidates = sorted(set(active) - removed)
        vals = {rows[i]["value"] for i in candidates}
        state = (
            "review"
            if broken or len(vals) > 1
            else "confirmed"
            if len(vals) == 1
            else "unknown"
        )
        report[topic] = {
            "state": state,
            "value": next(iter(vals)) if state == "confirmed" else None,
            "citations": candidates,
            "superseded": sorted(removed),
            "review": pending + broken,
            "history": list(rows),
            "unresolved_conflict": len(vals) > 1,
        }
    return report


def update(path, policy, folder):
    for p in (path, policy, folder):
        full = Path(os.path.abspath(p))
        check(not str(full).startswith(("\\\\", "//")), "local files only")
        if os.name == "nt":
            check(
                len(full.drive) == 2
                and ":" not in str(full)[2:]
                and ctypes.windll.kernel32.GetDriveTypeW(full.anchor) == 3,
                "local fixed drive only",
            )
        for item in [*reversed(full.parents), full]:
            check(
                not item.is_symlink()
                and not getattr(item, "is_junction", lambda: False)(),
                "choose paths without links",
            )
    check(
        folder.resolve() not in {x.resolve() for x in (*path.parents, *policy.parents)},
        "use a separate output directory",
    )
    if folder.exists():
        for f in folder.iterdir():
            check(
                f.name in {"history.jsonl", "current.json", "Read me.txt"}
                and not f.is_symlink()
                and f.is_file()
                and f.stat().st_nlink == 1,
                "use a dedicated folder",
            )
        if any(folder.iterdir()):
            check((folder / "history.jsonl").is_file(), "no matching history")
    check(policy.stat().st_size <= 1024**2, "policy too large")
    owners = json.loads(policy.read_text(encoding="utf-8-sig"), object_pairs_hook=pairs)
    check(
        type(owners) == dict
        and all(
            type(v) == list
            and all(
                type(a) == list and len(a) == 2 and all(type(k) == str for k in a)
                for a in v
            )
            for v in owners.values()
        ),
        "policy must map topics to source and speaker pairs",
    )
    events = list(rows(path))
    check(events, "empty source")
    folder.mkdir(exist_ok=True)
    history = folder / "history.jsonl"
    stored = history.read_bytes() if history.exists() else b""
    packed = b"".join(enc(x) + b"\n" for x in events)
    check(
        packed.startswith(stored) and (not stored or stored.endswith(b"\n")),
        "history changed; restore the original lines or use another folder",
    )
    # Never rewrite the history. A checkpoint can be rebuilt after an interrupted render.
    if len(packed) > len(stored):
        with history.open("ab") as out:
            out.write(packed[len(stored) :])
    now = {
        "policy_sha": sha(enc(owners)),
        "history_sha": sha(packed),
        "records": len(events),
        "topics": reduce_claims(events, owners),
    }
    view = [
        f"Read {len(events)} lines. Quotes are from your input. Check them against the original conversation.",
        "Plans, opinions and guesses stay in history. The separate trust file names who can confirm each topic.",
        "",
    ]
    for name, t in now["topics"].items():
        view.append(
            f"{name} | {t['state']} | {t['value'] or '?'} | evidence {', '.join(t['citations']) or 'none'}"
        )
        if t["review"]:
            view.append("Check " + ", ".join(i for i, _ in t["review"]))
    view.append("\nHistory in the original order")
    for x in events:
        view.append(
            f"#{x['line']}  {x['id']}  {x['date']}  {x['speaker']} @ {x['source']}  {x['kind']}  {x['quote']}"
        )
    for k, v in [
        ("current.json", enc(now)),
        ("Read me.txt", "\n".join(view).encode("utf8")),
    ]:
        tmp = folder / (k + ".new")
        with tmp.open("xb") as f:
            f.write(v)
        tmp.replace(folder / k)
    return now


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("Use ledger.py input.jsonl authority.json output-directory")
    try:
        print(
            "Processed", update(*map(Path, sys.argv[1:]))["records"], "lines locally."
        )
    except Exception as e:  # noqa: BLE001 - keep private transcript contents out of CLI errors
        raise SystemExit(
            "Notebook stopped. Check the format, authority file and prior history. "
            + type(e).__name__
        ) from None
