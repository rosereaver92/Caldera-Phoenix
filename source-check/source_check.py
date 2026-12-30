"""Offline Phoenix 3 follow-up for six two-source questions. Uses no model client."""

import argparse
import json
import re
import sys
from collections.abc import Iterable
from pathlib import Path

LABELS = tuple(f"H{i}" for i in range(1, 7))
FULL = (
    set(LABELS)
    | {f"K{i}" for i in range(1, 8)}
    | {f"P{i}" for i in range(1, 6)}
    | {"MODULE"}
)
SOURCE = re.compile(r"^S[0-9]{3} ")
REFERENCE = re.compile(r"\bS[0-9]{3}\b")
QUESTION = re.compile(r"^(H[1-6]) ")
VALUE = re.compile(r"[a-z]+\|S[0-9]{3},S[0-9]{3}")
PROMPT = (
    "Recheck each question independently using only {scope}. "
    "Trace the two facts in the order asked. Use the item kept, never the rejected one. "
    "A later correction supersedes the old choice. Give their source IDs in the order "
    "requested by each question, even if a different line comes first in the text. "
    "Return a single JSON object with exactly six string keys H1 through H6. "
    "Each value must be one lowercase plant name, a vertical bar and two source IDs "
    "exactly like fern|S000,S001. No spaces inside values. No Markdown or explanation."
)


def unique(fields: list[tuple[str, str]]) -> dict[str, str]:
    values = dict(fields)
    if len(values) != len(fields):
        raise ValueError("Duplicate JSON key.")
    return values


def parse(text: str) -> dict[str, str]:
    """Accept only the six-answer object or an original 19-field Phoenix answer."""
    obj = json.loads(text, object_pairs_hook=unique)
    if not isinstance(obj, dict) or set(obj) not in (set(LABELS), FULL):
        raise ValueError("Expected the six H fields or a full 19-field Phoenix answer.")
    if not all(isinstance(v, str) for v in obj.values()):
        raise ValueError("All answer fields must be strings.")
    return {k: obj[k] for k in LABELS}


def read_answers(path: Path) -> dict[str, str]:
    return parse(path.read_text(encoding="utf-8-sig"))


def make_prompt(lines: Iterable[str], cited: dict[str, str] | None = None) -> str:
    """Keep source lines and questions in document order. Never take an answer key."""
    sources: list[str] = []
    questions: dict[str, str] = {}
    source_ids: set[str] = set()
    for raw in lines:
        line = raw.rstrip("\r\n")
        if SOURCE.match(line):
            if not line[5:].strip() or line[:4] in source_ids:
                raise ValueError("Empty source or repeated leading source ID.")
            source_ids.add(line[:4])
            sources.append(line)
        elif m := QUESTION.match(line):
            key = m.group(1)
            if key in questions or not line[3:].strip():
                raise ValueError("Duplicate or empty question.")
            questions[key] = line
    if set(questions) != set(LABELS) or len(sources) < 6:
        raise ValueError(
            "Need at least six source lines and one question each for H1 to H6."
        )

    if cited is None:
        scope = "the complete list of source lines"
        parts = ["\n".join(sources), "\n".join(questions.values())]
    else:
        scope = "its quoted lines"
        parts = []
        # Some lines describe two sources, so retain each matching line in full.
        for label in LABELS:
            if not VALUE.fullmatch(cited[label]):
                raise ValueError(f"Malformed citation pair for {label}.")
            ids = set(REFERENCE.findall(cited[label]))
            selected = [s for s in sources if ids.intersection(REFERENCE.findall(s))]
            if len(ids) != 2 or any(
                sum(ref in REFERENCE.findall(s) for s in selected) != 1 for ref in ids
            ):
                raise ValueError(f"Missing, repeated or ambiguous source for {label}.")
            parts.append("\n".join([questions[label], *selected]))
    return PROMPT.format(scope=scope) + "\n\n" + "\n\n".join(parts)


def score(reference: dict[str, str], response: dict[str, str]) -> dict:
    """Only exact matches count. Report labels, never the supplied answers."""
    if any(not VALUE.fullmatch(reference[k]) for k in LABELS):
        raise ValueError("Reference values must look like fern|S000,S001.")
    misses = [k for k in LABELS if reference[k] != response[k]]
    return {
        "correct": len(LABELS) - len(misses),
        "total": len(LABELS),
        "misses": misses,
    }


def main(argv: list[str] | None = None) -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    prompt = commands.add_parser(
        "prompt", help="Extract a follow-up prompt for local review."
    )
    prompt.add_argument("document", type=Path)
    prompt.add_argument(
        "--cited", type=Path, help="Select only sources cited in an earlier answer."
    )
    prompt.add_argument(
        "--out", type=Path, help="Create a new UTF-8 file instead of printing."
    )
    grade = commands.add_parser(
        "score", help="Compare the six H fields with supplied ground truth."
    )
    grade.add_argument("reference", type=Path)
    grade.add_argument("response", type=Path)
    args = cli.parse_args(argv)
    try:
        if args.command == "score":
            print(
                json.dumps(
                    score(read_answers(args.reference), read_answers(args.response))
                )
            )
            return 0
        cited = read_answers(args.cited) if args.cited else None
        with args.document.open(encoding="utf-8-sig") as f:
            body = make_prompt(f, cited)
        if args.out:
            with args.out.open("xb") as dest:
                dest.write(body.encode("utf-8"))
        else:
            print(body)
    except FileExistsError:
        cli.error("Output already exists. Choose a new file.")
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        cli.error("Invalid UTF-8 text or JSON.")
    except ValueError as err:
        cli.error(str(err))
    except OSError:
        cli.error("Cannot open input or create output.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
