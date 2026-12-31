"""Regrade the two later Qwen studies without a model, network or GPU."""

import csv
import json
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import recheck as rc
from extract import short_text


def unpack(name):
    reader = zlib.decompressobj()
    data = reader.decompress((HERE / name).read_bytes(), 8 * 1024 * 1024)
    rc.require(reader.eof and not reader.unused_data, "Compressed paper is invalid")
    return data


def table(name):
    with (HERE / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def verify(export=None):
    study = rc.load(HERE / "study.json")
    schema = rc.load(HERE / "response_format.json")["json_schema"]["schema"]
    keys = set(study["pairs"][0]["expected"])
    rc.require(
        set(schema["required"]) == set(schema["properties"]) == keys
        and not schema["additionalProperties"]
        and all(v == {"type": "string"} for v in schema["properties"].values()),
        "Expected blank string fields",
    )
    papers = {i: unpack(f"paper{i}.zlib") for i in range(1, 4)}
    scores, med, gate = rc.audit(study, papers.__getitem__)
    summary = table("../night/qwen.csv")
    rc.require(len(summary) == 6 and gate["speed_gate"], "Three pairs required")
    for i, pair in enumerate(study["pairs"], 1):
        rc.require(pair["A"]["reply"] == pair["B"]["reply"], "Answers differed")
        for arm, setup in [("A", "Stock"), ("B", "Compact")]:
            (row,) = [
                r for r in summary if r["paper"] == str(i) and r["setup"] == setup
            ]
            run = pair[arm]
            args = study["arms"][arm]
            for col, wanted in {
                "request_seconds": run["time_ns"] / 1e9,
                "read_tokens_per_second": run["read_tps"],
                "reply_tokens_per_second": run["reply_tps"],
                "prefill_cap": int(args["cap"].split(":")[1]),
                "resident_gib": args["budget"],
                "under_600": int(run["time_ns"] < 600_000_000_000),
                "perfect_under_600": int(
                    run["time_ns"] < 600_000_000_000 and run["score"] == 20
                ),
            }.items():
                rc.require(float(row[col]) == wanted, f"Inconsistent {col}")
            for col, field in [
                ("score_of_20", "score"),
                ("input_tokens", "input"),
                ("reused_tokens", "reused"),
                ("request_nanoseconds", "time_ns"),
                ("output_tokens", "output"),
                ("observed_chunk", "chunk"),
            ]:
                actual = (
                    list(map(int, run[field])) if field == "chunk" else [run[field]]
                )
                rc.require([int(row[col])] == actual, f"Inconsistent {col}")
        if export:
            (export / f"structured{i}.txt").write_bytes(papers[i])
    for arm, runs in scores.items():
        points = 60 - sum(len(bad) for _, bad in runs)
        passed = sum(t < 600_000_000_000 and not bad for t, bad in runs)
        print(
            f"Structured {arm}  {med[arm] / 1e9:.3f} s  {points}/60  {passed}/3 strict"
        )
    print(f"Median time saved  {100 * (1 - med['B'] / med['A']):.2f}%")
    rows = table("million-followup.csv")
    studies = rc.load(HERE / "million.json")
    rc.require(len(rows) == len(studies) == 3, "Missing follow-up")
    for i, (row, pair) in enumerate(zip(rows, studies), 1):
        body = unpack(f"million{i}.zlib")
        extract = short_text(body.decode()).encode()
        if export:
            (export / f"million{i}.txt").write_bytes(body)
            (export / f"extract{i}.txt").write_bytes(extract)
        rc.require(
            int(row["paper"]) == i
            and pair["primary"]["source_tokens"]
            == int(row["source_tokens"])
            >= 1_000_000,
            "Source length",
        )
        times = []
        for stage, source, count in [
            ("primary", body, "input_tokens"),
            ("review", extract, "review_input"),
        ]:
            result = pair[stage]
            rc.require(
                rc.digest(source) == result["source_sha"]
                and rc.digest(result["reply"].encode()) == result["answer_sha"],
                "Source or answer hash",
            )
            rc.require(
                result["input_tokens"]
                == result["source_tokens"] + 23
                == int(row[count])
                and result["cached"]
                == int(row["cached" if stage == "primary" else "review_cached"])
                == 0,
                "Fresh tokens",
            )
            rc.require(0 < result["output_tokens"] <= 2048, "Output length")
            for side in ("input", "output"):
                measured = 1000 * result[side + "_tokens"] / result[side + "_ms"]
                rc.require(abs(measured - result[side + "_tok_s"]) < 0.11, "Token rate")
            if stage == "primary":
                rc.require(
                    result["output_tokens"] == int(row["output_tokens"])
                    and result["input_tok_s"] == float(row["read_tps"])
                    and result["output_tok_s"] == float(row["write_tps"]),
                    "Primary rates",
                )
            reply = json.loads(result["reply"], object_pairs_hook=rc.unique)
            bad = rc.misses(reply, pair["expected"])
            rc.require(
                20 - len(bad) == result["score"] == int(row[stage + "_score_of_20"]),
                "Score mismatch",
            )
            seconds = result["request_wall_ns"] / 1e9
            times.append(seconds)
            rc.require(
                abs(seconds - float(row[stage + "_seconds"])) < 0.000051,
                "Time mismatch",
            )
            print(
                f"Paper {i}  {stage}  {seconds:.3f} s  {20 - len(bad)}/20  missed {bad}"
            )
        for col, source in [
            ("first_send_through_review_seconds", "wall_first_send_to_review_end_s"),
            ("preparation_through_review_seconds", "preparation_through_review_s"),
            ("preparation_through_release_seconds", "preparation_through_release_s"),
        ]:
            rc.require(
                abs(float(row[col]) - pair[source]) < 0.000051, "Interval mismatch"
            )
        rc.require(
            sum(times)
            <= float(row["first_send_through_review_seconds"])
            < float(row["preparation_through_review_seconds"])
            < float(row["preparation_through_release_seconds"]),
            "Clock order",
        )


if __name__ == "__main__":
    dest = None
    if len(sys.argv) == 3 and sys.argv[1] == "--export":
        dest = Path(sys.argv[2])
        dest.mkdir(exist_ok=False)
    elif len(sys.argv) > 1:
        raise SystemExit("Optional argument  --export NEW_DIRECTORY")
    verify(dest)
