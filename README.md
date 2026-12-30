# Caldera Phoenix 3.0

**1M context on a Radeon RX 9070 XT with 16 GB of VRAM and 32 GB of system RAM.** Phoenix pairs a Windows launcher for [Caldera](https://github.com/yassinsolim/caldera) with a set of Qwen4 35B A3B STQ 3-bit experiments you can inspect and repeat.

![Three fresh 1M prompts per configuration. Median time fell from 16 minutes to 12 minutes 27 seconds with 56 out of 60 checks in both cases.](docs/1m-results.png)

*Qwen4 only. The drawing is approximate. The labels show measured medians.*

The compact build returned the same answer byte for byte on all three pairs, including four mistakes. Median request time fell **22.2%**. Both configurations missed the goal of full marks in under ten minutes. The timings include the answer and exclude model loading. The tests used synthetic records, short answers and zero reused prompt tokens.

**Which models finished 1M in one go?** Qwen4 did it in all six new runs. In an earlier, separate test, Muse Aggressive STQ handled 1,008,882 input tokens in 34m 49s and scored 16/16. Gemma needed nine sections and a final summary. Regular Muse passed at 249K and missed the 1M deadline. MiniCPM5 passed a 195K lookup. Each test had different questions and scoring.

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

[Caldera](https://github.com/yassinsolim/caldera) supplies the inference engine and already supports the million-token Qwen run. Phoenix adds Windows startup checks, memory settings, a repeatable benchmark and an optional source patch. The patch groups compatible experts and reuses temporary memory while reading the prompt. Running the normal shortcut does not enable it. [Tempest](https://github.com/rimuwu1/tempest) is a separate project. Neither side of this comparison ran Tempest.

On this machine an extra host copy of a long conversation nearly exhausted Windows commit headroom. Caldera exposes settings that prevent it. Phoenix sets the minimum conversation parking length above the entire supported context, limits the resident expert budget, keeps one active request and monitors commit headroom. No driver, pagefile or engine change is required.

See [earlier benchmark instructions](BENCHMARK.md), [comparison data](comparison.csv) and [component notices](NOTICE.md). Engine binaries, model files, the GPU runtime and local credentials stay outside this repository.

## Support the project

If these tests helped you decide what to try on your own PC, [support Phoenix on Ko-fi](https://ko-fi.com/oneandonlydiowashere). Contributions help with RAM and storage for future runs. All data and tools here are available without a donation.
