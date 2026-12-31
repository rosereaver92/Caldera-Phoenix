# Keeping old facts while recording corrections

With Python 3.12, run `python -I -B try_notebook.py` in this directory. This is an offline example. Jo's car starts red. A plan to paint it pink leaves it red. Jo's explicit correction makes it blue. Max's later claim cannot change Jo's record.

To inspect the details run `python -I -B ledger.py example.jsonl trust.json notes`. Open `notes/Read me.txt`. The current answers are in current.json. history.jsonl contains every original line, its number, time and chain of checksums. The history grows only if earlier lines are identical. Keep a backup. Checksums detect edits against a known source and do not authenticate speakers or protect files from a deliberate rewrite.

## Input

Use one UTF-8 JSON object per line in original message order. Copy the example. Include a short unique id, source, speaker, ISO timestamp with timezone in date, topic, kind, exact value and a quote containing that value. Confidence may be high, medium, low or unknown. Roles are descriptive. Trust is a separate topic-to-source-and-speaker file under your control. A person merely claiming a role has no power to change a fact. Never accept a trust file from the materials under review.

- A confirmed statement is eligible if its source and speaker are approved. A correction names the prior record in replaces and cannot predate that record. All dates here are statement times.
- For versioned statements only the highest accepted version is current. A rejected version or later repetition has no priority. Conflicting winners need review. Missing and cyclic correction links stop a conclusion. Low-confidence statements stay in history.
- An opinion, intent, plan or hypothesis stays visible without being treated as an event.
- The quote check verifies literal containment in the supplied record. For ordinary conversation, a person still needs to check that the quote is complete, properly attributed and correctly interpreted. Keep original material private. Only process inputs you are entitled to use.

Append lines to your source and rerun using the same dedicated local output folder. Use a new folder if changing earlier lines. Work with one process at a time. In case of an interrupted write preserve the old files and rebuild from the original input into a new directory. A changed authority file recalculates the current view. Its hash appears in current.json.

## Small document experiment

`references.py` follows a precise grammar for synthetic MARK, INDEX, FORWARD, ENTRY and CHANGE lines. It answers the matching question format. It cannot interpret arbitrary prose. The example checks an answer which requires a backward jump in the document. It withholds the answer when the destination is removed. `overlap_core.py` measures both sides of section boundaries with a supplied tokenizer and chat template. More overlap costs extra tokens and does not guarantee better recall. There is no chat engine in this folder.
