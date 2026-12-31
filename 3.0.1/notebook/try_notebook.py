"""Small offline public demonstration with negative controls. No network calls."""

import sys
import tempfile
from pathlib import Path

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from ledger import check, update
from overlap_core import edge
from references import answer, collect


def run():
    with tempfile.TemporaryDirectory() as d:
        dest = Path(d) / "output"
        src = D / "example.jsonl"
        short = Path(d) / "partial.jsonl"
        short.write_bytes(b"".join(src.read_bytes().splitlines(keepends=True)[:4]))
        t = update(short, D / "trust.json", dest)
        check(t["topics"]["Car"]["value"] == "red", "original car")
        t = update(src, D / "trust.json", dest)
        check(t == update(src, D / "trust.json", dest), "repeat")
        check(
            t["topics"]["Car"]["value"] == "blue"
            and t["topics"]["Car"]["superseded"] == ["n0"],
            "correction",
        )
        check(t["topics"]["Door"]["value"] == "west", "high rejected version")
        check(t["topics"]["Room"]["state"] == "review", "conflicting rooms")
        check(t["topics"]["Trips"]["state"] == "unknown", "intent mistaken for fact")
        check(t["topics"]["Missing"]["state"] == "review", "missing correction")
        check(t["topics"]["Cows"]["value"] is None, "low confidence")
        try:
            update(short, D / "trust.json", dest)
        except ValueError:
            pass
        else:
            raise ValueError("rewritten history allowed")
    src = """ENTRY B844 gold
MARK M01 live today
INDEX O170 B430
ENTRY B430 lead
FORWARD B430 B844
CHANGE B430 2 accepted red
CHANGE B430 3 rejected green"""
    q = """M01: for each key
LINK: use INDEX for O170
CHAIN: use INDEX for O170
VERSION: use B430
CURRENT: use INDEX for O170"""
    rows = list(collect(src))
    result = answer(rows, q)
    check(
        result["answers"]
        == {
            "M01": "today",
            "LINK": "lead",
            "CHAIN": "gold",
            "VERSION": "red",
            "CURRENT": "red",
        },
        "references",
    )
    check(result["paths"]["CHAIN"] == ["L3", "L5", "L1"], "citations")
    check("CHAIN" in answer(rows[1:], q)["unresolved"], "missing destination guessed")
    check(
        edge("a" * 4000, 2000, 500, len, -1) == 1500
        and edge("a" * 4000, 2000, 500, len, 1) == 2500,
        "boundary",
    )
    print(
        "Passed. The car changed from red to blue. The destination is gold. Missing evidence stays missing."
    )


if __name__ == "__main__":
    run()
