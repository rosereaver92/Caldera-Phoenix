# Phoenix 3.0 · five local models

**Qwen finished the new million-token exams fastest with the compact build, but still missed the ten-minute target.** A simpler helper interface improved Gemma in an isolated test. Muse remained the preferred writing option. MiniCPM5 generated short answers quickly, with important quality failures.

The test machine ran Windows with a Ryzen 7 7800X3D, 32 GB DDR5 and a 16 GB Radeon RX 9070 XT. Every document, delivery task and writing scenario here was synthetic. Workloads, tokenizers and scoring rules differ. The results support comparisons within each test.

| Model | Tested format | Main Phoenix 3.0 work |
| --- | --- | --- |
| Qwen4 35B A3B | STQ 3-bit, Caldera | Fresh paired exams and Hermes jobs |
| Gemma 4 26B A4B | Huihui NVFP4-F8, Caldera | Hermes jobs and helper interface |
| Muse Glimmer 1.5 30B | Abliterated IQ3_XXS GGUF, Vulkan | Hermes jobs and writing |
| Muse Glimmer 1.5 30B Aggressive | HauhauCS RCO IQ3_S STQ, Caldera | Text-only writing |
| MiniCPM5 15B A2.5B Unbound | Q4_K_M GGUF, Vulkan | Writing and ledger retrieval |

## Qwen · six new full reads

Only Qwen took the [three paired million-token exams](../benchmarks/). Each request read 1,044,491–1,044,503 fresh tokens and wrote 201–202 tokens. The 1,048,576-position window includes the answer. The same weights produced identical text on both sides of each pair.

| Configuration | Median read tokens/s | Median generated tokens/s | Median total | Score | Under 600 s with 20/20 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 1,091.7 | 59.2 | 960.312 s | 56/60 | 0/3 |
| Compact experiment | 1,405.2 | 60.4 | 746.750 s | 56/60 | 0/3 |

The combined settings reduced median time by 22.2%. Reviewing all numbered sources after grading recovered the four missed linked answers in a short follow-up. It left the exam scores unchanged.

## Hermes · 36 paired jobs and 21 follow-ups

Six jobs tested a lookup, multiplication, a sourced draft, an independent helper, a correction and cancellation. Each ran once per model before and after a reminder to wait for evidence and respect revisions. Temporary profiles used controlled tools. Input counts include system instructions, prior messages and helper calls. Job times include a fresh Hermes worker, model calls, helper work and verification. Engine startup is separate.

| Model | Window | Input per call, both rounds | Passes before → reminder | Median job seconds before → reminder |
| --- | ---: | ---: | ---: | ---: |
| Qwen | 1,048,576 | 2,689–13,097 | 5/6 → 5/6 | 37.42 → 33.48 |
| Gemma | 131,072 | 9,212–9,886 | 3/6 → 3/6 | 42.92 → 45.50 |
| Muse | 262,144 | 3,132–11,309 | 5/6 → 6/6 | 40.41 → 41.50 |

- **Qwen** retained old details after both changes. A fresh-draft rule passed once in two further attempts. Five required fields produced two correct final notes, but invalid attempts first caused one strict failure.
- **Gemma** failed to start the helper in both rounds, preventing the two dependent changes from being tested. A single goal field passed the three missed tasks and then a 6/6 repeat. A separate native middleware test passed 6/6 with 2,031–9,139 input tokens per call and a 14.97 s median job. These results apply to the isolated workflow only.
- **Muse** timed out at 600.203 s on the first cancellation after 18 calls. The reminder helped but slowed the correction from 69.047 to 290.531 s. A three-iteration helper limit passed cancellation in 43.187 s and correction in 67.906 s. Both changes were queued during helper work.

[All Hermes jobs](hermes.csv) include timings, call counts, input bounds and failures. A blank queue time means no measured steering delay. Jobs without a started helper cannot establish whether that model would honor a mid-task change.

## Writing · 120 attempts

Two rounds of 12 English tasks covered advice and debate, fictional personal notes, and fiction or roleplay. Both Muse routes used low reasoning, a 262,144 window and FP16 cache for Muse or NVFP4 for Aggressive. MiniCPM5 used a 32,768 window and FP16 cache. Each setting ran at temperature 0 and then 0.5. Each round included all tasks.

| Setting | Input range | Median read tokens/s | Median generated tokens/s | Median time | Normal stops | Blank |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Muse | 822–871 | 1,173.0 | 42.9 | 9.659 s | 24/24 | 0 |
| Muse Aggressive | 822–871 | 1,474.8 | 34.9 | 9.529 s | 24/24 | 0 |
| MiniCPM5 direct | 691–738 | 4,713.1 | 233.0 | 0.917 s | 23/24 | 0 |
| MiniCPM5 reasoning | 689–736 | 4,602.4 | 231.0 | 4.028 s | 9/24 | 12 |
| MiniCPM5 expanded | 689–736 | 4,612.7 | 230.0 | 4.595 s | 22/24 | 2 |

Each attempt allowed 896 generated tokens, including hidden reasoning. The expanded run allowed 3,072 total and capped visible text at 896. Generated rates include hidden tokens and measure a different quantity from visible typing speed. Total writing time includes independent input counting and excludes model startup. One direct MiniCPM5 dialogue repeated until its limit. All truncated and empty attempts remain in the denominator.

Two blinded AI judges per comparison scored task completion out of four and style out of three. The same 48 Muse answers were reused in three comparisons with fresh anonymous labels. A critical error or unusable answer ruled out a win. A tie stayed with Muse. MiniCPM5 earned **0/4 wins in each category at each setting** against the better Muse answer for each task. Correcting a scoring bug that could favor empty replies changed no category decision. This is a small sample involving subjective judgments.

[Writing timings](writing.csv) give per-setting medians. [Writing scores](writing_scores.csv) show mean points out of seven for each case. A denotes advice, N notes and F fiction. The Muse columns use their original review. Later reviewers rescored the same Muse text, so these columns alone cannot reconstruct every later vote.

Two Muse warm-up attempts failed before scoring. One Aggressive run completed its answers but initially failed temporary-directory cleanup. Another attempt stopped before scoring during a process check. MiniCPM5 needed a template check that accepted a missing final line break. These startup issues contributed no extra scored replies.

## MiniCPM5 · 14 separate retrieval probes

The [ledger tests](ledger.csv) checked three codes and a revised date. Direct mode found only 2/4 at 4,066 tokens. Enabling reasoning recovered the same ledger and passed fresh controls. On the same 129,257-token input, switching the cache from FP16 to Q8 cut request time from 155.076 to 125.642 seconds, a 19.0% reduction in this one comparison. A new **194,774-token** ledger returned 4/4 in 274.165 s at 756.3 reading and 40.0 generated tokens/s. This used a 196,608-position window. The advertised 524,288 positions remain untested here. The clock covers the request through its answer, excluding ledger construction and token calibration.

## Historical context · separate earlier tests

These older tests used different documents and grading rules. The Long study checked twelve lookups and four questions about links or changes. Its source token count excludes instructions. A sectioned run submits multiple shorter requests, including overlap and synthesis when available.

| Model and method | Source or measured input | Elapsed | Correct |
| --- | ---: | ---: | ---: |
| Gemma · 131K window, nine sections plus synthesis | 1,008,733 source | 7m 45s | 13/16 |
| Muse Aggressive · 262K FP16, five sections plus synthesis | 1,008,730 source | 17m 29s | 15/16 |
| Muse Aggressive · 1M NVFP4, one request | 1,008,730 source | 34m 49s | 16/16 |
| Muse GGUF · 262K FP16, separate Muse 1.0 document test | 249,110 input | 9m 29s | 20/20 |

Gemma's 7m 45s was the total for **ten requests** with 1,015,640 prompt tokens summed across them. Its initial nine-section reader and both 262K trials failed to yield usable final answers. In two short trials, malformed JSON failed strict grading even though 10/16 values were present.

Muse Aggressive actually processed **1,008,882 prompt tokens** including instructions in the long single request. It read at 495 tokens/s and generated at 17.9 tokens/s. The five-section comparison used 1,084,582 prompt tokens over six requests. Changing the cache and request structure together prevents a cache-only speed claim.

In earlier Muse GGUF tests, all three million-token attempts missed the 600-second deadline. The final logged batches had processed only 143,360–146,432 tokens. A 259,343-token request also exhausted its answer budget. The successful 249,110-token test shortened the background and enlarged the answer budget.

[Historical measurements](historical.csv) keep these trials separate. Empty cells indicate unavailable or inapplicable measurements. A missing final answer is unscored. Earlier timings exclude model loading. These measurements establish neither a universal maximum context nor sustained long-form output quality.
