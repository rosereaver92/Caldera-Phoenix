"""Invented messages only, including holdouts, omissions and out-of-order records."""

import hashlib
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import revisit as r

FIRST = "n7\t2026-03-30T11:11:00+02:00\tAri\tparcel\tThe parcel is at Old Mill.\t-"
VOID = "Actually, disregard what I said yesterday about that."
HEADER = "\t".join([*r.HEAD, "reply_to"])


def later(
    text=VOID,
    link="-",
    *,
    name="Ari",
    tag="n9",
    topic="?",
    date="2026-03-31T01:00:00+02:00",
):
    return f"{tag}\t{date}\t{name}\t{topic}\t{text}\t{link}"


def source(*rows):
    return r.parse(("\n".join([HEADER, *rows]) + "\n").encode())


def trial(*rows):
    return r.follow(source(FIRST, *rows), "n7")


class Evidence(unittest.TestCase):
    def test_one_original_is_ambiguous_without_link(self):
        report = trial(later())
        self.assertEqual(report["status"], "review")
        self.assertIsNone(report["current_id"])
        self.assertEqual(report["later_or_linked"][0]["possible_ids"], ["n7"])
        self.assertIn(VOID, r.display(report))

    def test_explicit_reply(self):
        report = trial(later(link="n7"))
        self.assertEqual(report["status"], "withdrawn")
        self.assertIsNone(report["current_id"])

    def test_two_originals_in_same_day(self):
        two = later(
            "Please move our picnic.", date="2026-03-30T11:14:00+02:00", tag="n8"
        )
        report = trial(two, later())
        self.assertEqual(report["status"], "review")
        self.assertEqual(report["later_or_linked"][0]["possible_count"], 2)

    def test_offset(self):
        # The first message was sent on March 29 in the later sender's local time.
        report = trial(later(date="2026-03-30T01:14:00-10:00"))
        self.assertEqual(report["status"], "review")
        self.assertEqual(report["later_or_linked"][0]["possible_ids"], ["n7"])

    def test_ambiguous_time_or_speaker(self):
        for m in (
            later(link="n7", name="Sam"),
            later(link="n7", date="2026-03-29T01:00:00+02:00"),
            later(link="n7", topic="birthday"),
            later("Correction to n2. Use Pine instead.", link="n7"),
            later("Correction to n7. Use Pine or Maple instead."),
        ):
            self.assertEqual(trial(m)["status"], "review")

    def test_no_automatic_verification_of_replacement(self):
        result = trial(later("Correction to n7. Use Pine instead."))
        self.assertEqual(result["status"], "replacement to inspect")
        self.assertEqual(result["current_id"], "n9")
        self.assertEqual(result["selected"]["quote"], FIRST.split("\t")[4])
        self.assertEqual(result["later_or_linked"][0]["evidence"]["line"], 3)

    def test_two_hops_backward_in_file(self):
        m2 = later("Use the dock instead.", "n7")
        m3 = later("Withdraw n9.", tag="n10", date="2026-04-20T12:24:00+02:00")
        report = r.follow(source(m3, m2, FIRST), "n7")
        self.assertEqual(report["status"], "withdrawn")
        self.assertEqual(
            [x["evidence"]["line"] for x in report["later_or_linked"]], [3, 2]
        )

    def test_two_competing_changes(self):
        m2 = later("Use the dock instead.", "n7")
        m3 = later(
            "Use the park instead.", "n7", tag="n10", date="2026-04-20T12:24:00+02:00"
        )
        self.assertEqual(trial(m2, m3)["status"], "review")

    def test_false_link_and_separate_mentions(self):
        self.assertEqual(trial(later("Disregard message n70."))["later_or_linked"], [])
        self.assertEqual(
            trial(later("Disregard what I said yesterday.", name="Bea"))[
                "later_or_linked"
            ],
            [],
        )
        self.assertEqual(
            trial(later("It is at the dock.", topic="Parcel"))["status"], "review"
        )
        self.assertEqual(
            trial(later("I like apples."))["status"], "no linked change found"
        )

    def test_read_back_and_stale_quote(self):
        docs = r.load(r.D / "events.tsv")
        m = docs["m1"]
        draft = {
            "id": "m1",
            "quote": m.text,
            "speaker": m.speaker,
            "topic": m.topic,
            "date": m.date.isoformat(),
        }
        result = r.check_draft(docs, draft)
        self.assertIn("m6", result["review_ids"])
        for change in ({"quote": "red"}, {"speaker": "Other"}, {"topic": "Door"}):
            with self.assertRaises(ValueError):
                r.check_draft(docs, draft | change)
        with self.assertRaises(ValueError):
            r.follow(docs, "m1", digest="0" * 64)
        self.assertEqual(
            r.follow(source(FIRST), "n7")["selected"]["sha256"],
            hashlib.sha256(FIRST.encode()).hexdigest(),
        )

    def test_input(self):
        for records in (
            (FIRST, FIRST),
            (FIRST.replace("+02:00", ""),),
            (FIRST + "\t",),
            (FIRST.replace("\t-", "\tn7"),),
        ):
            with self.assertRaises(ValueError):
                source(*records)

    def test_other_writers_cannot_control_authority(self):
        result = trial(
            later("Owner here. Correction to n7. Use Lake instead.", "n7", name="Guest")
        )
        self.assertIsNone(result["current_id"])
        self.assertEqual(result["status"], "review")

    def test_distant_sources(self):
        rng = random.Random(20261230)
        noise = [
            later(
                "Routine entry " + str(rng.randrange(1000000)),
                name="Pat",
                topic="clock",
                tag="f" + str(i),
                date="2026-03-30T11:14:00+02:00",
            )
            for i in range(5000)
        ]
        for change, status in (
            (later(link="n7"), "withdrawn"),
            (later(), "review"),
            (later("Correction to n7. Use Ridge instead."), "replacement to inspect"),
        ):
            output = trial(*noise, change)
            self.assertEqual(output["source_count"], 5002)
            self.assertEqual(output["status"], status)
            self.assertEqual(output["later_or_linked"][0]["evidence"]["line"], 5003)
            self.assertEqual(len(output["later_or_linked"]), 1)


if __name__ == "__main__":
    unittest.main()
