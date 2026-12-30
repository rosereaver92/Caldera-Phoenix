# Phoenix 3.0 · three paired million-token reads

**The compact configuration reduced median request time by 22.2% on this machine.** Both configurations returned byte-identical text on each pair and made the same four mistakes across 60 checks. Neither met the goal of a complete, correct answer in under 600 seconds on all three documents.

| Configuration | Input chunk cap | Actual chunk | Resident expert budget | Median read tokens/s | Median generated tokens/s | Median total | Checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A · original Caldera | 8,192 | 8,192 | 0.5 GiB | 1,091.7 | 59.2 | 960.312 s | 56/60 |
| B · experimental compact build | 16,384 | 14,336 | 1.0 GiB | 1,405.2 | 60.4 | 746.750 s | 56/60 |

The ordinary companion launcher uses the original engine. Reproducing B requires the [separate compact build](../compact/). Build, input chunk size and RAM budget changed together. These measurements cannot isolate the effect of any single change.

## Verify offline

From the repository root with Python 3.12 and its standard library, run

```sh
python -I -B benchmarks/verify.py
```

The script recreates three synthetic documents from [study.json](study.json) in memory. It checks SHA-256 hashes for the prompts and original replies in [runs.csv](runs.csv), compares token accounting and timing fields, recomputes exact scores, checks pair order and prints the medians. The [follow-up table](followups.csv) is scored separately. No network connection, GPU, model files or package install are required. This verifies internal consistency of the published records. Independent timing measurements require running the model again.

To write the inputs and reference material into a **new directory**, run

```sh
python -I -B benchmarks/verify.py --export replay
python -I -B benchmarks/verify.py --score 1 replay/first1.json
```

Each numbered exam has three files. Only `exam1.txt`, `exam2.txt` and `exam3.txt` are model inputs. The `first*.json` files contain the original replies. The `reference*.json` files contain expected values for the six linked questions. Keep all answers outside the model request. The second command scores the published first reply at 18/20. Substitute your own plain JSON reply file and exam number for a new comparison.

## Repeat the live comparison

The original machine used Windows 11, a Ryzen 7 7800X3D, 32 GB DDR5-6000, a Radeon RX 9070 XT with 16 GB VRAM, driver 32.0.32031.5009 and an NVMe SSD. Both builds used [Caldera bde86b0](https://github.com/yassinsolim/caldera/tree/bde86b041fc8f2fafcd383c5c481438c35274101) as their source base and the same Qwen4 35B A3B STQ 3-bit weights. Model and measured executable hashes, exact settings, public seeds and synthetic questions are in [study.json](study.json). A locally compiled binary may have a different hash.

1. Prepare both engines separately. Keep a single active request, 1,048,576 positions, NVFP4 cache, DFlash2 with spec 8, the same reserves, and the settings above. Preserve the stock launcher's protections. Finish other GPU workloads first.
2. Use a fresh server process per row. Follow the measured order of exams and arms, **1A, 1B, 2B, 2A, 3A, 3B**. Record startup separately. Give the model the short arithmetic smoke question from the study file in an independent request and check for 223.
3. Read the raw UTF-8 exam file, preserving LF endings. Send its exact text as the sole user message to the local chat completions endpoint. Use temperature 0, reasoning effort `none`, streaming with usage and a 2,048-token reply allowance. Avoid a shared conversation. Require a normal stop and a complete stream.
4. Time the whole request through the last output. Keep startup, smoke test and document preparation separate. Record actual engine counts including chat formatting. Require at least one million input tokens, zero prompt tokens reused and room for the reply. The OS may retain model data in memory. Engine reading and writing rates use the corresponding engine durations. They exclude some of the time seen by the caller.
5. Save the exact assistant text without reasoning or stream framing. Score it independently using `--score`. The original harness also asked the worker to write 48 consecutive assignments after the timed request as a separate control. Release that worker before the next row. Keep failures in the record.

The 20 checks cover seven active codes, six linked answers with ordered source IDs, five literal edits, a one-line function and the response schema. The offline scorer compares the 19 string values exactly and checks the schema, rejecting duplicate JSON keys. The live harness additionally checked patch application and function syntax. All published edit and function strings matched their references. The verifier never runs model-generated code.

## What failed and what helped

| Exam | Input tokens | A, seconds | B, seconds | Both scored | Mistakes |
| --- | ---: | ---: | ---: | ---: | --- |
| 1 | 1,044,491 | 968.297 | 747.172 | 18/20 | Reversed one citation pair and chose the rejected item |
| 2 | 1,044,493 | 959.187 | 746.750 | 19/20 | Chose the rejected station |
| 3 | 1,044,503 | 960.312 | 745.141 | 19/20 | Cited a platform record for a vault question |

After scoring, the original engine reread short excerpts for all 18 linked questions. Rereading the cited lines moved the score from **14/18 to 17/18**. Including every numbered source line reached **18/18**. The final method used 467–472 input tokens and 3.734–4.531 seconds per request, plus extraction and one shared 9.05-second startup for that group. The session startup value repeats in the CSV for clarity. Count it once per method.

See [source-check](../source-check/) for the extraction experiment. The documents had explicit labels, and the method was tried after observing the errors. These assisted checks leave the original 56/60 scores unchanged. Three synthetic documents on one PC cannot establish general accuracy or performance on other hardware. The examples are now public and should be treated as replay cases for future tests.
