# RX 9070 XT, 32 GB RAM and one million tokens

The question for this release was whether the same PC could finish reading and answering sooner without losing points. Three documents each went through two configurations on Windows with HIP. All six requests used more than a million actual input tokens. Each process started fresh and reported zero prompt tokens reused.

| Median of three fresh requests | Stock | Compact |
| --- | ---: | ---: |
| Time through the last token | 960.312 s | 746.750 s |
| Input tokens per second | 1,091.7 | 1,405.2 |
| Generated tokens per second | 59.2 | 60.4 |
| Total points over all three documents | 56/60 | 56/60 |

Most of the time went into reading. The compact configuration saved about **3 minutes 34 seconds** at the median. The full answers were only 201–202 tokens long. This test says little about writing very long replies. The target was 20/20 in under 600 seconds on each exam. Neither configuration reached it.

[Check the data and regenerate the inputs](benchmarks/README.md) · [Inspect the source patch](compact/README.md) · [Review the errors](source-check/README.md)

## What to try on the hardware you have

First record the time to read a fresh prompt on your current setup. Then try just the input chunk cap in an isolated test. The cap sets the largest piece the engine may process at once. The actual size depends on the available memory. Keep the same weights, context limit and memory reserves, and check that the answers still match.

These single-run screens used the same 131,281-token document and returned the same 20/20 answer. They helped select settings before the three new documents were created. They are separate from the million-token results.

| Engine | Chunk cap | Actual chunk | Resident expert budget | Total seconds |
| --- | ---: | ---: | ---: | ---: |
| Stock | 8,192 | 7,936 | 0.5 GiB | 103.984 |
| Stock | 16,384 | 10,240 | 0.5 GiB | 90.172 |
| Newer upstream | 16,384 | 10,240 | 0.5 GiB | 89.734 |
| Compact | 16,384 | 13,312 | 0.5 GiB | 79.938 |
| Compact | 16,384 | 13,312 | 1.0 GiB | 78.656 |
| Compact | 16,384 | 13,312 | 1.5 GiB | 78.672 |

Doubling the cap on the stock engine saved 13.8 seconds here. The 0.016-second difference between the last two rows is too small to treat as a win. The resident budget controls how much system memory the engine sets aside for experts. We did **not** compare 32 GB with 64 GB of installed RAM.

Stock and compact share [the original base](https://github.com/yassinsolim/caldera/tree/bde86b041fc8f2fafcd383c5c481438c35274101). The [newer upstream revision](https://github.com/yassinsolim/caldera/tree/03f6a0eac9e4b31ca8a1fb957a9d2de410453bb3) was a separate screen. It passed an interrupted-request check, stopping at 16,384 of 262,344 tokens and answering the next question correctly in 1.95 seconds. Short CPU-sharing probes offered no clear speed advantage. All six full-length requests held their NVFP4 attention cache on the GPU. The [Tempest disk cache code](https://github.com/rimuwu1/tempest/blob/435cc3041a179108574d5ada60ee7a887d11a545/src/models/qwen4exp/kernels/kv_disk.cpp#L817-L845) groups adjacent reads from SSD. We did not port or benchmark it. Some model expert weights were read from storage through a separate path.

The compact build groups expert work and reuses temporary space on a specific GPU and model path. The tested 1M configuration also increased the input cap and resident budget. Only the combined change was measured at full length. The standard launchers keep their previous behavior. Building the patch is optional.

## A correct citation can still support a wrong answer

One document said station 32 had been rejected and station 24 retained. Both builds cited the correct decision and contents records. Both chose pine from station 32. The answer was willow at station 24.

The same model then got short excerpts in a separate session. With just the lines it had cited it recovered three of the four mistakes. With all numbered source lines it recovered the fourth. The second approach took about four seconds per short request plus extraction and one separate startup. The synthetic documents made those lines easy to identify. These follow-ups were designed after seeing the mistakes and do not change the initial scores.

## Other local experiments

The [five-model report](model-results/README.md) includes the earlier 1M results, 57 Hermes jobs, writing trials and retrieval data. Qwen and Muse Aggressive have each finished a single request over 1M tokens here. Only Qwen ran the three new paired exams. Gemma covered a million-token document in nine sections plus a final synthesis. The patch does not install these models or modify Hermes.

- **Gemma in Hermes.** A helper failed to start on three tasks using the normal tool declaration. The other three tasks passed. A native test plugin exposing one text field for the helper's goal passed all six in a temporary profile, including a correction and cancellation. The helper had access only to invented delivery slips. General desktop use remains untested. [Inspect the one-field declaration offline](helper-example/README.md).
- **MiniCPM5 Unbound Q4_K_M.** On the same 129,257-token lookup with reasoning enabled, an FP16 cache took 155.076 seconds and a Q8 cache took 125.642 seconds. Each got four values right. A new 194,774-token Q8 lookup passed in 274.165 seconds. This was a narrow retrieval test. The model missed two details on an earlier direct 4,066-token check without reasoning.
- **Muse and MiniCPM5.** Across 12 English tasks, the two existing Muse options remained the writing choices. MiniCPM5 produced short replies quickly but failed to earn a role against the better Muse result per task. Two blinded AI reviewers scored the anonymous answers in each comparison. That is a small synthetic preference test.

## Limits and attribution

These measurements come from one Ryzen 7 7800X3D, one RX 9070 XT and 32 GB of DDR5-6000 on Windows. Identical replies on three pairs cannot establish equal quality in general. The documents contain repetitive filler and explicitly labeled evidence. Changing the prompt, drivers or background load can change the outcome.

Caldera Phoenix is an independent companion to Jesús Gulfo's Caldera. Codex assisted with implementation, test orchestration, analysis and documentation. Results come from actual local runs. Only synthetic benchmark material, selected measurements and source files are included. See [component notices](NOTICE.md).
