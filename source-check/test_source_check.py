"""Tests for the offline reader and exact-match scorer."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from source_check import FULL, LABELS, main, make_prompt, parse, read_answers, score

ROOT = Path(__file__).resolve().parent
DOC = ROOT / "demo.txt"
DEMO = DOC.read_text(encoding="utf-8").splitlines()
REF = read_answers(ROOT / "reference.json")
FIRST = read_answers(ROOT / "first-answer.json")


class SourceCheckTests(unittest.TestCase):
    def test_extract(self):
        body = make_prompt(iter(DEMO))
        self.assertNotIn("empty vases", body)
        self.assertNotIn(REF["H5"], body)
        self.assertEqual(12, sum(s.startswith("S") for s in body.splitlines()))
        self.assertLess(body.index("S102"), body.index("S109"))
        self.assertFalse(body.endswith("\n"))

    def test_crlf(self):
        self.assertEqual(make_prompt(DEMO), make_prompt(x + "\r\n" for x in DEMO))

    def test_cited_prompt_keeps_inline_sources(self):
        body = make_prompt(DEMO, FIRST)
        h4 = body.split("\n\n")[4]
        self.assertTrue(h4.startswith("H4 "))
        self.assertIn("S105", h4)
        self.assertIn("S112", h4)
        self.assertNotIn("S106", h4)

    def test_cited_prompt_does_not_supply_plant_answers(self):
        alt = {k: "unseen|" + v.split("|")[1] for k, v in FIRST.items()}
        self.assertEqual(make_prompt(DEMO, FIRST), make_prompt(DEMO, alt))

    def test_broken_reference(self):
        for v in ("rose|S100,S113", "mint|S106,S106", "rose S106 S113"):
            with self.subTest(v=v), self.assertRaises(ValueError):
                make_prompt(DEMO, FIRST | {"H5": v})

    def test_missing_question(self):
        with self.assertRaises(ValueError):
            make_prompt(DEMO[:-1])

    def test_duplicate_question_or_source(self):
        for line in ("H2 Repeat?", "S102 Another plant."):
            with self.subTest(line=line), self.assertRaises(ValueError):
                make_prompt(DEMO + [line])

    def test_bad_json(self):
        for value in (
            '{"H1":"x","H1":"y"}',
            "[]",
            json.dumps(REF | {"H1": 9}),
            json.dumps(REF | {"extra": "x"}),
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse(value)

    def test_full_answer(self):
        answer = dict.fromkeys(FULL, "x") | REF
        self.assertEqual(parse(json.dumps(answer)), REF)

    def test_exact_score(self):
        self.assertEqual(
            score(REF, FIRST), {"correct": 4, "total": 6, "misses": ["H2", "H5"]}
        )
        self.assertEqual(score(REF, REF)["correct"], len(LABELS))
        self.assertEqual(score(REF, REF | {"H1": REF["H1"] + " "})["misses"], ["H1"])

    def test_cli_score(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            result = main(
                ["score", str(ROOT / "reference.json"), str(ROOT / "first-answer.json")]
            )
        self.assertEqual(result, 0)
        self.assertEqual(json.loads(buf.getvalue()), score(REF, FIRST))

    def test_cli_prompt(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            result = main(
                ["prompt", str(DOC), "--cited", str(ROOT / "first-answer.json")]
            )
        self.assertEqual(result, 0)
        self.assertEqual(buf.getvalue(), make_prompt(DEMO, FIRST) + "\n")

    def test_output_must_be_new(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            main(["prompt", str(DOC), "--out", str(DOC)])
        self.assertEqual(error.exception.code, 2)
        self.assertEqual(DOC.read_text(encoding="utf-8").splitlines(), DEMO)


if __name__ == "__main__":
    unittest.main()
