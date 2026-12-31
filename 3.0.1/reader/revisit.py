"""Find later evidence for a selected transcript message, using raw messages only."""

from __future__ import annotations

import datetime as dt
import hashlib
import re
import sys
from bisect import bisect_left
from dataclasses import dataclass
from pathlib import Path

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
import reader

HEAD = ["id", "date", "speaker", "topic", "message"]
ID = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9._-]{0,79}")
HINT = re.compile(
    r"\b(?:disregard|correction|correcting|cancel|retract|withdraw|scratch|"
    r"forget|ignore|mistaken|mistake|outdated|wrong|instead|no longer|"
    r"take (?:it|that) back|actually|never mind|changed my mind)\b",
    re.IGNORECASE,
)
TIME = re.compile(r"\byesterday\b", re.IGNORECASE)
REF = re.compile(
    r"^(?:correction to|correcting|disregard|ignore|retract|withdraw|scratch)"
    r" (?:message )?([A-Za-z0-9_-][A-Za-z0-9_.-]*?)(?:[.!,:\s]+|$)",
    re.IGNORECASE,
)
RETRACT = re.compile(
    r"(?:actually,?\s*)?(?:please\s+)?(?:disregard|ignore|retract|withdraw|"
    r"forget|scratch) (?:that|this|it|my (?:earlier|previous|last) message|"
    r"what I said(?: yesterday)?(?: about that)?)\s*[.!]?",
    re.IGNORECASE,
)
MAX = 32 * 1024**2


@dataclass(frozen=True)
class Message:
    id: str
    date: dt.datetime
    speaker: str
    topic: str
    text: str
    line: int
    parent: str
    digest: str

    def citation(self):
        return {
            "id": self.id,
            "line": self.line,
            "date": self.date.isoformat(),
            "speaker": self.speaker,
            "topic": self.topic,
            "quote": self.text,
            "sha256": self.digest,
            "reply_to": self.parent,
        }


def ensure(ok):
    if not ok:
        raise ValueError(
            "Check transcript format, original quote, message IDs and dates."
        )


def reference(text):
    found = REF.match(text)
    if found and found[1].casefold() not in {
        "it",
        "the",
        "that",
        "this",
        "what",
        "my",
        "our",
        "your",
        "yesterday",
        "last",
        "earlier",
    }:
        # A final dot can delimit a sentence or be part of a message ID.
        token = text[found.start(1) :].split(maxsplit=1)[0].rstrip(",!:")
        return token.rstrip(".")
    return ""


def parse(data):
    ensure(0 < len(data) <= MAX)
    lines = data.decode("utf-8-sig").splitlines()
    head = lines[0].split("\t")
    ensure(head in (HEAD, HEAD + ["reply_to"]) and 1 < len(lines) <= 150001)
    source = {}
    for line, raw in enumerate(lines[1:], 2):
        cells = raw.split("\t")
        ensure(len(cells) == len(head) and "\x00" not in raw)
        key, stamp, speaker, topic, text = cells[:5]
        parent = cells[5] if len(cells) > 5 else ""
        if parent == "-":
            parent = ""
        date = dt.datetime.fromisoformat(stamp)
        ensure(
            date.tzinfo
            and key not in source
            and ID.fullmatch(key)
            and not key.endswith(".")
        )
        ensure(not parent or (ID.fullmatch(parent) and parent != key))
        ensure(all(x and x == x.strip() for x in (speaker, topic, text)))
        ensure(len(speaker) <= 120 and len(topic) <= 160 and len(text) <= 5000)
        source[key] = Message(
            key,
            date,
            speaker,
            topic,
            text,
            line,
            parent,
            hashlib.sha256(raw.encode("utf8")).hexdigest(),
        )
    return source


def load(path):
    p = reader.local(path)
    ensure(p.is_file() and p.suffix.lower() == ".tsv" and p.stat().st_size <= MAX)
    return parse(p.read_bytes())


def possible_day(mine, moment):
    """Use the later message's local day, not the current PC's timezone."""
    end = moment.replace(hour=0, minute=0, second=0, microsecond=0)
    begin = end - dt.timedelta(days=1)
    left = bisect_left(mine, (begin,))
    right = bisect_left(mine, (end,))
    return left, right


def follow(source, key, *, exact=None, digest=None):
    """Read originals again even if a summarizer supplied just the first message."""
    ensure(key in source)
    first = source[key]
    ensure(exact is None or exact == first.text)
    ensure(digest is None or digest == first.digest)
    linked = {key}
    seen = []
    holds = set()
    current = key
    result = "no linked change found"
    ordered = sorted(source.values(), key=lambda x: (x.date, x.line))
    mine = sorted((a.date, a.id) for a in ordered if a.speaker == first.speaker)
    positions = {a: i for i, (_, a) in enumerate(mine)}
    # This deliberately follows one selected author. Other speakers never rewrite it.
    for m in ordered:
        if m.id == key:
            continue
        named = reference(m.text)
        targets = {v for v in [m.parent, named] if v}
        explicit = targets & linked
        same = (
            first.topic not in {"?", "-"}
            and first.topic.casefold() == m.topic.casefold()
        )
        hint = bool(HINT.search(m.text))
        if m.date < first.date and not explicit:
            continue
        reason = ""
        possible = []
        count = 0
        if explicit:
            referenced = source[next(iter(sorted(explicit)))]
            if len(targets) > 1 or m.date <= referenced.date:
                reason = "conflicting references or dates"
                holds.add(m.id)
            elif m.speaker != first.speaker:
                reason = "different speaker, check authority"
                if hint:
                    holds.add(m.id)
            elif (
                m.topic not in {"?", "-"} and first.topic not in {"?", "-"} and not same
            ):
                reason = "conflicting topic"
                holds.add(m.id)
            elif hint and current != referenced.id:
                reason = "another change to an older message"
                holds.add(m.id)
            elif hint:
                linked.add(m.id)
                targeted = re.fullmatch(
                    r"(?:disregard|retract|withdraw|ignore|scratch) (?:message )?"
                    + re.escape(referenced.id)
                    + r"[.!]?",
                    m.text,
                    re.IGNORECASE,
                )
                if RETRACT.fullmatch(m.text) or targeted:
                    result = "withdrawn"
                    reason = "direct withdrawal"
                    current = None
                elif re.fullmatch(
                    r"(?:correction to (?:message )?"
                    + re.escape(referenced.id)
                    + r"[.:,]?\s+)?use [\w -]{1,80} instead[.!]?",
                    m.text,
                    re.IGNORECASE,
                ) and not re.search(
                    r"\b(?:not|if|unless|might|maybe|or|would)\b", m.text, re.IGNORECASE
                ):
                    result = "replacement to inspect"
                    reason = "explicit replacement"
                    current = m.id
                else:
                    reason = "linked wording needs a reader"
                    holds.add(m.id)
            else:
                reason = "linked reply"
                linked.add(m.id)
                if m.speaker == first.speaker:
                    holds.add(m.id)
        elif (
            not targets and hint and m.speaker == first.speaker and TIME.search(m.text)
        ):
            left, right = possible_day(mine, m.date)
            if not same and not any(left <= positions[a] < right for a in linked):
                continue
            count = right - left
            possible = [x[1] for x in mine[left : min(left + 32, right)]]
            reason = (
                "possible reference to yesterday"
                if count == 1
                else "unclear date reference"
            )
            holds.add(m.id)
        elif same and m.date >= first.date:
            reason = "another mention of the topic"
            if m.speaker == first.speaker or hint:
                holds.add(m.id)
        elif (
            hint
            and not targets
            and m.speaker == first.speaker
            and m.topic in {"?", "-"}
        ):
            reason = "possible change without a clear reference"
            holds.add(m.id)
        else:
            continue
        seen.append(
            {
                "reason": reason,
                "possible_ids": possible[:32],
                "possible_count": count,
                "evidence": m.citation(),
            }
        )
    if holds:
        result, current = "review", None
    return {
        "selected": first.citation(),
        "later_or_linked": seen,
        "status": result,
        "current_id": current,
        "review_ids": sorted(holds),
        "source_count": len(source),
    }


def check_draft(source, proposal):
    """Consume the existing transcript extractor's ID and verbatim quote."""
    candidate = proposal["id"]
    ensure(candidate in source)
    original = source[candidate]
    ensure(
        original.speaker == proposal["speaker"]
        and original.topic == proposal["topic"]
        and original.date == dt.datetime.fromisoformat(proposal["date"])
    )
    return follow(source, candidate, exact=proposal["quote"])


def display(result):
    status = result["status"]
    notes = {
        "review": "Pause here. Check the messages below before using the old answer.",
        "withdrawn": "The author withdrew this. No replacement has been established.",
        "replacement to inspect": "Check the replacement and its author in the original.",
        "no linked change found": "No linked change found. The transcript may still be incomplete.",
    }
    out = [notes[status], f"{result['source_count']:,} messages searched."]
    cards: list[dict] = [
        {"reason": "Original", "evidence": result["selected"]},
        *result["later_or_linked"],
    ]
    for item in cards:
        m = item["evidence"]
        out += [
            "",
            f"{item['reason']}  ·  line {m['line']}  ·  {m['id']}",
            f"{m['speaker']}  ·  {m['date']}",
            m["quote"],
        ]
        if item.get("possible_ids"):
            out.append("Possible earlier messages  " + ", ".join(item["possible_ids"]))
    return "\n".join(out)


def show():
    import tkinter as tk
    from tkinter import filedialog, messagebox, simpledialog
    from tkinter.scrolledtext import ScrolledText

    root = tk.Tk()
    root.withdraw()
    try:
        name = filedialog.askopenfilename(
            parent=root,
            title="Choose a local Phoenix transcript",
            filetypes=[("Phoenix transcript", "*.tsv")],
        )
        if not name:
            return
        initial = load(name)
        key = simpledialog.askstring(
            "Look for later changes",
            "Enter a message ID from the first column.",
            parent=root,
        )
        if not key:
            return
        ensure(key in initial)
        result = follow(load(name), key, digest=initial[key].digest)
        root.title("Phoenix   ·   Check a correction")
        root.geometry("840x580")
        body = ScrolledText(root, wrap="word", font=("Segoe UI", 12), padx=20, pady=20)
        body.pack(expand=True, fill="both")
        body.insert("1.0", display(result))
        body.configure(state="disabled")
        root.deiconify()
        root.mainloop()
    except (ValueError, OSError, reader.Refusal, OverflowError, tk.TclError):
        messagebox.showerror(
            "Check the transcript",
            "Choose a local UTF-8 TSV in the sample format with a valid message ID. Nothing was saved.",
            parent=root,
        )
    finally:
        try:
            root.destroy()
        except tk.TclError:
            pass


if __name__ == "__main__":
    show()
