# Can the 9070 XT answer correctly in ten minutes?

Three fresh pairs on an RX 9070 XT. Median request time fell from **9m 13s to 7m 25s** (19.6% less waiting). Stock scored **36/60** and compact scored **36/60**. Both wrote an invalid answer on the first paper. Neither met the ten-minute, perfect-answer target.

I wanted to see how much of a big document I could hand to the PC I already have. The three test documents here contain invented records. Each one asks for a short answer that can be checked against a key. There are no chat exports in this experiment.

## The six completed requests

| Paper | Fresh input tokens | Stock seconds | Compact seconds | Stock score | Compact score |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 1,044,489 | 552.968 | 444.844 | 0/20 | 0/20 |
| 2 | 1,044,492 | 446.578 | 367.813 | 18/20 | 18/20 |
| 3 | 1,044,503 | 651.860 | 463.922 | 18/20 | 18/20 |

All six reported zero reused input tokens. The answers matched byte for byte on **3/3** pairs. Compact finished sooner on **3/3**. Three pairs on one Windows PC are a small sample. They tell us little about long writing or other people's documents.

| Setup | Median reading tokens/s | Median reply tokens/s | Median loading seconds |
| --- | ---: | ---: | ---: |
| A | 1,900.1 | 59.4 | 9.70 |
| B | 2,365.3 | 59.4 | 9.84 |

Request time includes the read and the answer. Loading, the short control request and the after-test checks are separate. Reading and reply rates come from the engine counters. Time to first text includes the read. The timings in [study.json](study.json) allow the same comparisons with more precision.

**How the first answer scored zero.** Each reply should have 19 text fields. There is a point per correct value and one for the shape of the object. Neither reply on the first paper parses as JSON. The checker therefore has zero fields to compare. Some values might still appear in the text. Correct values in a broken object are unusable to a strict consumer. Open the first pair in the data file to inspect what the model actually wrote.

**Interrupted attempt.** The first compact attempt on paper 3 was stopped by request before the answer. It has no score. A separate process repeated the whole document. The original decision rule requires at least two faster pairs, at least 5% less median time, no newly missed checks and no aborted attempts. The interruption remains recorded as `prior_abort`. The rule stayed closed. A normal user pause does not by itself indicate an engine defect.

## Recheck it without a graphics card

Download the complete repository and run these commands at its root with Python 3.12. They use the standard library. The last command writes three plain-text test documents into a new directory you choose.

```powershell
python -I -B 3.0.1/recheck.py
python -I -B 3.0.1/notebook/try_notebook.py
python -I -B 3.0.1/recheck.py --export new-paper-folder
```

The checker reads all three compressed documents, checks their hashes, checks recorded token counts and timings, then grades six saved answers. It can verify the consistency of the saved measurements. It cannot independently measure a GPU, recover omitted runs, prove that an engine reported cache use correctly or reproduce a fresh run by itself.

## Which binary ran?

The [compact build notes](../compact/README.md) and [provenance](../compact/provenance.json) describe the earlier 3.0 experiment. Its executable hash started with `d55ea1b77f`. For 3.0.1 the same source patch was built from scratch, linked and run. The tested compact executable had SHA-256 `4f6df774e36ffa935ed7fb3e155ce7241465c1426a3ae13ea8350e250b71f9a0`. See the two binary hashes in [study.json](study.json). A later rebuild can differ.

The Tempest pilot used a local Windows compatibility header in one host file, `src/core/krater_wait.cpp`. The installed HIP SDK lacked `hipDeviceGetLuid`. The header read the device ID from `hipGetDeviceProperties` and left Tempest's existing vendor and capacity fallback intact. The [upstream revision](https://github.com/rimuwu1/tempest/tree/435cc3041a179108574d5ada60ee7a887d11a545) alone does not include that local change. The pilot build is outside this package.

## Setup for a new comparison

- Ryzen 7 7800X3D, RX 9070 XT 16 GB, 32 GB RAM, Windows HIP. Qwen4 35B A3B STQ 3-bit, context 1,048,576, NVFP4, DFlash2, speculation 8. See the [launcher prerequisites](../LAUNCHER.md) and [compact source instructions](../compact/README.md).
- A used the installed original at `bde86b041fc8f2fafcd383c5c481438c35274101`, prefill `auto:8192`, resident budget 0.5 GiB. B used the clean compact rebuild against that revision with prefill `auto:16384` and 1.0 GiB. The engine, chunk ceiling and resident budget changed together. This study cannot isolate the speed of the patch alone.
- Start a separate engine for every arm. Use A then B for paper 1, B then A for 2, A then B for 3. After a short unrelated readiness check, pass exactly the exported text as one user message. Use temperature 0, reasoning off, streaming, a maximum of 2,048 output tokens and no output grammar. Check that the engine counted the same full input and reported zero reused tokens. A fresh rerun on a known paper is a replication, never another unseen test.
- Preserve errors, exhausted output budgets and incomplete attempts. Compare both the raw answers and which individual checks were missed. Require three complete, perfect answers each under 600 seconds before claiming success.

## Other engine experiments

The [16 screening requests](screens.csv) use shorter inputs. They include different memory settings, historical binaries, repeats and runs during compilation. Treat them as pilot observations. For 131,281 tokens, the specific runs s2, c12, c8 and c7 took 73.359, 50.937, 63.625 and 170.063 seconds respectively. All four scored 20/20. The chosen profiles are named in the table, and the observed chunks can be smaller than the cap.

The [four short engine comparisons](engines.csv) include matched stock controls and separate score checks on 12 forced tokens. The compact Qwen check matched all recorded log probabilities. The other three matched the top token on all 12 but their score distributions differed. Tempest's short Muse trial used a 262,144-token window and disabled lazy memory allocation for the candidate only after a stall. The larger Muse attempt failed a memory precheck. No million-token Tempest result follows from this.

## Keeping corrections separate from guesses

![Hand-drawn corrections example](../docs/notebook.png)

The [small notebook](notebook/README.md) keeps every original line and separates accepted corrections from plans, opinions and conflicts. It uses supplied records and explicit trust rules. It cannot discover a speaker's authority on its own.

[Original project and optional support](../README.md#support-the-project)
