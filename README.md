# Caldera Phoenix 3.0.1

**How much of a big chat export can a 16 GB RX 9070 XT and 32 GB of RAM read?**

In a Windows test using synthetic records, Qwen4 35B A3B STQ 3-bit read **1.04 million fresh tokens in a single request**. With the model loaded, the median wait through the final answer fell from **13m 54s to 10m 21s**. Stock Caldera and Phoenix Compact returned the same text on each paper. They made the same two mistakes, too.

[Run Phoenix on Windows](LAUNCHER.md) · [Check a correction offline](3.0.1/reader/README.md) · [Compare five Hermes profiles](3.0.1/hermes/README.md) · [Inspect the measurements](3.0.1/structured/README.md) · [Support Phoenix](https://ko-fi.com/oneandonlydiowashere)

## What changed in 3.0.1?

| Experiment | Stock Caldera | Phoenix Compact | Score for each setup |
|---|---:|---:|---:|
| [3.0, original papers](benchmarks/README.md) | 16m 00s | 12m 27s | 56/60 |
| [3.0.1, first papers](3.0.1/README.md) | 9m 13s | 7m 25s | 36/60 |
| [3.0.1, new papers with a blank answer form](3.0.1/structured/README.md) | 13m 54s | 10m 21s | 58/60 |

**Read across each row.** Each study used different synthetic documents. The 25.5% reduction in the last row compares Compact with stock on the same three papers. There is no measured 25.5% gain over Phoenix 3.0. The existing [HIP patch](compact/README.md) was rebuilt. The build, input chunk limit and memory budget changed together.

**What about ten minutes?** On three separate papers closer to 1,000,000 tokens, the full answers arrived in 9m 44s to 9m 47s. They scored 17, 17 and 19 out of 20. A second request using just the labelled lines got 20/20 each time. Including preparation, the two steps took [10m 04s to 10m 07s](3.0.1/structured/million-followup.csv). A real export would need a reliable way to find those lines. Three perfect full reads under ten minutes remain an open goal.

## What can I use?

- **Find a correction.** The new [Correction Reader](3.0.1/reader/README.md) shows the original message and later replies side by side. Try the included example with Python and Tkinter on Windows. The [notebook](3.0.1/notebook/README.md) shows how to keep a history of who changed what.
- **Try Hermes.** The [five configuration examples, helper plugins and 76 recorded cases](3.0.1/hermes/README.md) cover Qwen Fast, Gemma Plus, Muse Plus, Muse Aggressive and MiniCPM5 Unbound. Gemma went from 3/6 to 6/6 on the small task set. Muse went from 5/6 to 6/6. Qwen Fast still missed an update. The examples print settings for an existing setup. The machine-specific shortcuts and credentials stay local.
- **Read a long archive in pieces.** [Muse Aggressive](3.0.1/studies/README.md) took 18m 02s in five pieces plus a final answer versus 34m 49s in one go with the same cache settings. It got all 16 values but cited one extra line. Gemma copied 54/54 records across 17 pieces of a two-million-token document and then ran out of room to finish the answer.
- **Choose an engine.** The included Windows launcher still uses stock [Caldera](https://github.com/yassinsolim/caldera). The separate Compact build powered the local Qwen Fast tests. [Tempest and newer Caldera trials](3.0.1/studies/README.md#engine-and-memory-checks) are recorded alongside memory use and failed checks. Tempest stayed experimental.

![Sketch of a phoenix checking a corrected record in a notebook after reading a million tokens](docs/notebook.png)

### Who suggested the tests?

Thanks to two people in [r/LocalLLM](https://www.reddit.com/r/LocalLLM/comments/1yx4pxy/).

- [u/Capt_Dread0](https://www.reddit.com/r/LocalLLM/comments/1yx4pxy/comment/19uwd4jui3hs2/) suggested keeping timestamps, explicit corrections and a running record, plus 1K–2K tokens of overlap. That led to the notebook and the section-boundary tests.
- [u/SirRobinBlibs](https://www.reddit.com/r/LocalLLM/comments/1yx4pxy/comment/19ux29sdmz6px/) suggested matching the memory settings, tracing replies back to the original messages and checking facts far apart. That led to the Muse rerun and the late-correction tests.

### Check the results yourself

Download the repository, extract it and run this from its root with Python 3.12. It checks the public examples, saved answers, timing tables and expected failures offline. No GPU, model, account or private conversation is needed.

~~~powershell
python -I -B 3.0.1/check_all.py
~~~

[Detailed replication steps and paper export](3.0.1/structured/README.md) · [Earlier free-form test and export](3.0.1/README.md) · [Writing and attachment limits](3.0.1/hermes/README.md#how-far-did-the-writing-tests-get) · [Notices](NOTICE.md)

Codex assisted with code, testing and documentation. The illustrations are AI-generated.

## Previous study · Phoenix 3.0

**1M context on a Radeon RX 9070 XT with 16 GB of VRAM and 32 GB of system RAM.** Phoenix pairs a Windows launcher for [Caldera](https://github.com/yassinsolim/caldera) with a set of Qwen4 35B A3B STQ 3-bit experiments you can inspect and repeat.

![Three fresh 1M prompts per configuration. Median time fell from 16 minutes to 12 minutes 27 seconds with 56 out of 60 checks in both cases.](docs/1m-results.png)

*Qwen4 only. The drawing is approximate. The labels show measured medians.*

The compact build returned the same answer byte for byte on all three pairs, including four mistakes. Median request time fell **22.2%**. Both configurations missed the goal of full marks in under ten minutes. The timings include the answer and exclude model loading. The tests used synthetic records, short answers and zero reused prompt tokens.

**Which models finished 1M in one go?** Qwen4 did it in all six 3.0 runs. In an earlier, separate test, Muse Aggressive STQ handled 1,008,882 input tokens in 34m 49s and scored 16/16. Gemma needed nine sections and a final summary. Regular Muse passed at 249K and missed the 1M deadline. MiniCPM5 passed a 195K lookup. Each test had different questions and scoring.

| What you want to do | Start here |
| --- | --- |
| Compare all five models | [Full results and limits](model-results/README.md) for long inputs, writing and Hermes tasks. |
| Test the simpler Gemma helper interface | [Offline example](helper-example/README.md) with one goal field. |
| Run Qwen on Windows | [Launcher guide](LAUNCHER.md). The existing shortcuts still use stock Caldera. |
| Reproduce the numbers without a GPU | [Verify the six runs](benchmarks/README.md) with Python 3.12. Rebuild the three inputs and check the recorded answers. |
| Try the memory-layout experiment | [Source patch and build notes](compact/README.md) for a pinned Caldera revision. Separate build required. |
| See why a correct citation can still lead to a wrong answer | [Run the small source check](source-check/README.md). It needs only Python. |
| Decide what to try before buying hardware | [Version 3.0 field notes](PHOENIX-3.md) with chunk size, memory and model comparisons. |

**A useful first experiment.** On a 131,281-token control, raising only the input chunk cap on the stock engine cut elapsed time from 104.0 to 90.2 seconds. Use a separate test setup, keep memory reserves intact and check the actual chunk the engine selects. Three settings changed together in the full comparison, so the full gain cannot be attributed to one switch.

## Existing launcher profiles

| Shortcut | Context limit | Best use |
| --- | ---: | --- |
| **Start.cmd** | 1,048,576 | Large archives and long conversations. Experimental for exact code edits and ordered citations. |
| **Start fallback.cmd** | 524,288 | Faster response on shorter jobs and lower physical memory demand. |
| **Status.cmd** | | Show the active limit and the largest input observed during validation. |
| **Stop.cmd** | | Ask the matching Phoenix worker to exit and release the GPU. |

In the earlier launcher validation, the highest profile took about **19 to 21 minutes** to begin answering two fresh prompts of just over 1.04 million tokens. It found all seven planted facts in each and scored **15/20 and 20/20** across the full checks. The largest fresh input was **1,044,591 tokens**. A follow-up reached **1,046,246 total input tokens**, including 1,046,080 reused tokens. Allow room for the response and check citations and code before using them. See [measured results and failures](RESULTS.md).

## Start locally

1. Use a working, trusted Windows installation of [Caldera at the tested revision](https://github.com/yassinsolim/caldera/tree/bde86b041fc8f2fafcd383c5c481438c35274101) with Python 3.12, the matching HIP runtime, a Qwen-only executable and the [STQ 3.000 bpw pack](https://huggingface.co/yassinsolim/Qwen4-35B-A3B-Caldera/tree/de932e8ec844d1f9bafbe58a927ca2dcc5096db8). Check the exact layout and dependencies in the [launcher guide](LAUNCHER.md).
2. Extract or clone this repository into a new subfolder of the installation. Keep the original launcher and settings. Finish any game or competing inference workload.
3. Double-click a start shortcut. First launch verifies the model. Once ready, the launcher opens [local chat](http://127.0.0.1:28746/). Use **Show key.cmd** if the local page asks for a key. Keep the key on this PC.
4. Use **Stop.cmd** before switching profiles, returning to the original launcher or starting a game. Closing the browser by itself leaves the server running.

If the launcher refuses to start, read the memory or GPU message. Phoenix never silently selects a smaller context. If a second, unrelated chat starts slowly, Caldera may need to reread the full prompt. Keep the previous messages unchanged for the best chance of reusing context.

## What Phoenix adds to Caldera

[Caldera](https://github.com/yassinsolim/caldera) supplies the inference engine and already supports the million-token Qwen run. Phoenix adds Windows startup checks, memory settings, a repeatable benchmark and an optional source patch. The patch groups compatible experts and reuses temporary memory while reading the prompt. Running the normal shortcut does not enable it. [Tempest](https://github.com/rimuwu1/tempest) is a separate project. The 3.0 comparison used stock and Compact only.

On this machine an extra host copy of a long conversation nearly exhausted Windows commit headroom. Caldera exposes settings that prevent it. Phoenix sets the minimum conversation parking length above the entire supported context, limits the resident expert budget, keeps one active request and monitors commit headroom. No driver, pagefile or engine change is required.

See [earlier benchmark instructions](BENCHMARK.md), [comparison data](comparison.csv) and [component notices](NOTICE.md). Engine binaries, model files, the GPU runtime and local credentials stay outside this repository.

## Support the project

If these tests helped you decide what to try on your own PC, [support Phoenix on Ko-fi](https://ko-fi.com/oneandonlydiowashere). Contributions help with RAM and storage for future runs. All data and tools here are available without a donation.
