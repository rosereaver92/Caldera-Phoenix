# Recheck a structured answer against numbered sources

The model can cite two real lines and still pick the wrong box. In the [small example](demo.txt), the judges rejected box 2 and kept box 8. The [first answer](first-answer.json) says mint, which was in box 2. The right plant is rose.

This Python tool prepares a second prompt directly from the source text. It can also score a saved answer against a supplied reference. It runs offline and uses only the Python standard library. It never loads a model or sends a message.

## Try the example

Run these commands inside `source-check` with Python 3.10 or newer.

```sh
python -I -B source_check.py score reference.json first-answer.json
python -I -B source_check.py prompt demo.txt
python -I -B source_check.py prompt demo.txt --cited first-answer.json
python -B -m unittest -v
```

The first command prints `{"correct": 4, "total": 6, "misses": ["H2", "H5"]}`. H2 reverses the requested citation order and H5 picks the rejected box. Both count as errors. The first answer and the reference in this folder are synthetic examples.

- **Default.** Include all numbered source lines in their original order, even distractors. This lets the model see a source it missed on the first pass.
- **Cited only.** Use `--cited` to place only the lines containing the first answer's two cited IDs under each question. Wrong citations can hide the right evidence.
- **Save a prompt.** Append `--out check.txt` to either prompt command. This creates a new UTF-8 file with LF line breaks and no final newline. It refuses to overwrite a file. Printing to the console includes a final newline.
- **Test a reply.** If you want to use a local model, give it the prompt alone in a fresh conversation. Save its JSON reply as `reply.json`, then run `python -I -B source_check.py score reference.json reply.json`. Keep the reference out of the chat. A completed comparison exits with code 0 even when answers miss. Invalid inputs produce an error and exit code 2.

## Replay one measured case

From the **repository root**, use a new output directory. The [benchmark guide](../benchmarks/README.md) describes the three synthetic exams.

```sh
python -I -B benchmarks/verify.py --export replay
python -I -B source-check/source_check.py prompt replay/exam1.txt --out replay/all1.txt
python -I -B source-check/source_check.py prompt replay/exam1.txt --cited replay/first1.json --out replay/cited1.txt
python -I -B source-check/source_check.py score replay/reference1.json replay/first1.json
```

Use 2 or 3 instead of 1 in the filenames for the other exams. The SHA-256 digests below cover only the UTF-8 user message in each original follow-up, before any model-specific chat template. Use `--out` for byte comparisons.

| Exam | All source lines | Cited lines |
| --- | --- | --- |
| 1 | `de11d8f4f1fdd442c95e92a95a289f3a09a51c2db308155cf4e9d0236e1e375a` | `2c5415f78e6dfa8417dd50f4f44382b5a2cae83ad67160a0de6753eedd70172f` |
| 2 | `fdfe8199ba1d69c60a14c5986f0d7b07d9ea01bf97f21d78b23406c8f5b50bfa` | `a8aa22476982182e4494315c4494c40623a3aa0f6645598bd76e36d5e752f188` |
| 3 | `00dec2619ba7c1562e9812585077a3247607112d3183c865d2b0d15ecec763b0` | `7fa9cccfc200419ce2088d148e9b691a9838c17192670ccbf89abeb63a4b37ed` |

## What counts as a source

This experiment uses six two-step plant questions. It depends on the structure of the [example](demo.txt).

1. Supply a UTF-8 document with at least six source lines. Each starts in column one with a unique leading ID such as `S123` and a space. A line can include another ID. The whole line is retained.
2. Include exactly one question per label `H1` through `H6`, each starting a line and followed by a space. Other lines are skipped, including unlabelled continuation lines. Inspect the generated prompt before using it. Source text is copied as supplied.
3. The score command accepts a JSON object with the six H fields or a full 19-field Phoenix answer. All fields must be strings. It compares only H1 through H6 against the supplied reference, including spelling and citation order. A reference value looks like `rose|S106,S113`. Duplicate JSON keys are rejected.

## What the test showed

Across the three original exams, the model got 14 of 18 linked questions right. After seeing the failures, we tried two separate follow-ups with the installed Qwen settings. Cited lines yielded 17/18. All numbered source lines yielded 18/18. The latter requests used just 467–472 input tokens and took 3.734–4.531 seconds each, excluding extraction and startup. See [individual measurements](../benchmarks/followups.csv).

All six user messages matched the recorded prompts byte for byte in a local replay. This checks prompt construction. Generating new model replies is separate. Each follow-up only revisited six questions per document, and the original million-token scores stand. The records were labelled for this exercise. On arbitrary documents the same filter can miss evidence or return nothing.
