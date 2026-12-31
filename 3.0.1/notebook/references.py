"""Resolve quoted, typed records. This module has no access to the key, seed or generator."""

import re
from collections import defaultdict

grammar = re.compile(
    r"(?:MARK M\d+ (?:live|void) [a-z]+|INDEX O\d+ B\d+|FORWARD B\d+ B\d+|ENTRY B\d+ [a-z]+|CHANGE B\d+ \d+ (?:accepted|rejected) [a-z]+)"
)


def collect(source):
    offset = 0
    for n, line in enumerate(source.splitlines(keepends=True), 1):
        q = line.strip()
        if grammar.fullmatch(q):
            left = offset + line.index(q)
            yield {
                "id": "L" + str(n),
                "line": n,
                "chars": [left, left + len(q)],
                "quote": q,
            }
        offset += len(line)


def answer(rows, questions):
    by = defaultdict(list)
    seen = set()
    for r in rows:
        q = r["quote"]
        if r["id"] in seen:
            raise ValueError("Duplicate evidence ID")
        seen.add(r["id"])
        if not grammar.fullmatch(q):
            continue
        k, n, *v = q.split()
        if k == "MARK" and v[0] != "live" or k == "CHANGE" and v[1] != "accepted":
            continue
        by[k, n].append((int(v[0]) if k == "CHANGE" else 0, v[-1], r["id"]))
    result = {}
    traces = {}
    missing = {}
    asks = re.search(r"(?m)^(M\d+(?:, M\d+)*): for each key", questions)
    if not asks:
        raise ValueError("Unrecognized marks")
    for key in asks[1].split(", ") + ["LINK", "CHAIN", "VERSION", "CURRENT"]:
        path = []

        def single(kind, node, path=path):
            possible = by[kind, node]
            if not possible:
                raise ValueError("No evidence for " + kind + " " + node)
            best = max(t[0] for t in possible)
            if len({x for v, x, _ in possible if v == best}) != 1:
                raise ValueError("Conflicting " + kind + " " + node)
            value = next(x for v, x, _ in possible if v == best)
            path.extend(c for v, x, c in possible if v == best)
            return value

        try:
            if key.startswith("M"):
                value = single("MARK", key)
            else:
                q = re.findall("(?m)^" + key + r": .*?\b([BO]\d+)\b", questions)
                if len(q) != 1:
                    raise ValueError("Missing or ambiguous question")
                node = q[0]
                if node.startswith("O"):
                    node = single("INDEX", node)
                if key == "CHAIN":
                    target = single("FORWARD", node)
                    if target == node:
                        raise ValueError("Self reference")
                    node = target
                value = single(
                    "CHANGE" if key in ("CURRENT", "VERSION") else "ENTRY", node
                )
            result[key] = value
        except ValueError as e:
            missing[key] = str(e)
        traces[key] = path
    return {"answers": result, "paths": traces, "unresolved": missing}


def bind(items, source):
    """Check model quotes against exact complete records, not arbitrary substrings."""
    index = defaultdict(list)
    for row in collect(source):
        index[row["quote"]].append(row)
    out = []
    rejected = []
    for row in items:
        hits = index.get(row["quote"], [])
        if len(hits) != 1:
            rejected.append(row["id"])
            continue
        out.append(dict(hits[0], id=row["id"]))
    return out, rejected
