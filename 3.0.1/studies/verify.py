"""Recompute the reported comparisons from synthetic study aggregates, offline."""

import json
from pathlib import Path


def check(data):
    m = data["matched_muse"]
    single, old, new = (
        m[k] for k in ("historical_single", "historical_split", "same_settings_split")
    )
    assert single["window"] == new["window"] == 1048576
    assert single["kv"] == new["kv"] == "nvfp4"
    assert old["kv"] == "fp16" and old["window"] == 262144
    for split, expected in [(old, 15), (new, 16)]:
        rows = split["answers"].values()
        assert len(rows) == 16 and sum(split["records_by_passage"]) == 54
        correct = sum(row["correct"] for row in rows)
        exact = sum(
            row["correct"] and set(row["cited"]) == set(row["required"]) for row in rows
        )
        assert correct == split["values_correct"] == expected
        assert exact == split["correct_with_exact_sources"] == 15
    calls = m["six_calls"]
    assert len(calls) == 6 and all(call["reused"] == 0 for call in calls)
    assert (
        round(sum(c["client_s"] for c in calls) + m["local_overhead_s"], 3)
        == new["seconds"]
    )
    gaps = [c["native_generation_ms"] - c["api_generation_ms"] for c in calls]
    assert (
        all(d > 1 for d in gaps + [m["warmup_delta_ms"]])
        and round(sum(gaps), 1) == 194.3
    )
    saved = single["seconds"] - new["seconds"]
    assert (
        round(saved, 3) == 1006.932
        and round(new["seconds"] - old["seconds"], 3) == 33.422
    )
    print(
        f"Muse saved {saved:.3f}s ({saved / single['seconds']:.1%}). Citation and timing checks failed."
    )

    for model, count, score, views in [
        ("gemma", 17, 0, [(4, 2), (3, 3), (6, 3)]),
        ("muse", 5, 15, [(3, 2), (3, 3), (3, 1)]),
    ]:
        n = data["notebook"][model]
        assert n["sections"] == count and n["passed"] is False
        assert n["answers"] == n["exact_citations"] == score and n["rules"] == 16
        assert n["unique_matched"] == n["document_records"] == 54 and n["dates"] == 9
        assert [r["phase"] for r in n["requests"]] == ["extract"] * count + [
            "synthesize"
        ]
        assert all(
            r["cached"] == 0 and r["input"] + r["generated"] <= n["window"]
            for r in n["requests"]
        )
        assert n["followup"]["linked_only"]["correct"] == 0
        for key, total, marks in zip(
            ("full", "clipped", "revisited"), (1621, 8, 19), views, strict=True
        ):
            entry = n["corrections"][key]
            assert entry["rows"] == total and entry["cached"] == 0
            assert set(entry["exact_topics"]) <= set(entry["correct_topics"])
            assert (entry["correct"], entry["exact"]) == marks
            assert (
                len(set(entry["correct_topics"])),
                len(set(entry["exact_topics"])),
            ) == marks
        print(
            f"{model} in {count} parts, {score}/16 with sources. Correction counts agree."
        )
    assert data["gemma_resume"] == {
        "original": "cited_answer",
        "reverse": "cited_answer",
        "missing": "gap_reported_and_blocked",
    }
    assert len(data["muse_reader"]) == 5
    assert all(
        c["released"] and not c["passed"] and c["survivors"] == 0
        for c in data["muse_reader"]
    )
    assert [v["bridged_test_spans"] for v in data["overlap"]] == [54, 162, 270]
    assert all(v["whole_records"] == 54 and v["spans"] == 324 for v in data["overlap"])

    screens = data["screens"]
    assert len(screens) == 16
    for key, elapsed in zip(
        ("s2", "c12", "c8", "c7"), (73.359, 50.937, 63.625, 170.063), strict=True
    ):
        r = screens[key]
        assert (r["input_tokens"], r["score_out_of_20"], r["request_s"]) == (
            131281,
            20,
            elapsed,
        )
    for variant, rows in data["qwen_memory"].items():
        assert len(rows) == 3 and all(row["desktop_timeouts"] == 0 for row in rows)
        print(
            variant,
            "max GPU, max shared, min available RAM, min commit headroom (MiB)",
            max(row["peak_gpu_mib"] for row in rows),
            max(row["peak_shared_mib"] for row in rows),
            min(row["min_ram_mib"] for row in rows),
            min(row["min_commit_mib"] for row in rows),
        )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without Python optimization flags to enable checks")
    check(
        json.loads(Path(__file__).with_name("results.json").read_text(encoding="utf-8"))
    )
