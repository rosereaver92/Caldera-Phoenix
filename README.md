# Caldera Phoenix

Run Qwen4 35B A3B STQ 3-bit on a Windows PC with a Radeon RX 9070 XT. Phoenix adds two launch profiles, checks available memory, starts a local authenticated chat server and provides a repeatable benchmark. It uses the existing Caldera engine without patching it.

## Choose a profile

| Shortcut | Context limit | Best use |
| --- | ---: | --- |
| **Start.cmd** | 1,048,576 | Large archives and long conversations. Experimental for exact code edits and ordered citations. |
| **Start fallback.cmd** | 524,288 | Faster response on shorter jobs and lower physical memory demand. |
| **Status.cmd** | | Show the active limit and the largest input observed during validation. |
| **Stop.cmd** | | Ask the matching Phoenix worker to exit and release the GPU. |

The highest profile took about **19 to 21 minutes** to begin answering two fresh prompts of just over 1.04 million tokens. It found all seven planted facts in each and scored **15/20 and 20/20** across the full checks. The largest fresh input was **1,044,591 tokens**. A follow-up reached **1,046,246 total input tokens**, including 1,046,080 reused tokens. Allow room for the response and check citations and code before using them. See [measured results and failures](RESULTS.md).

## Start locally

1. Use a working, trusted Windows installation of [Caldera at the tested revision](https://github.com/yassinsolim/caldera/tree/bde86b041fc8f2fafcd383c5c481438c35274101) with Python 3.12, the matching HIP runtime, a Qwen-only executable and the [STQ 3.000 bpw pack](https://huggingface.co/yassinsolim/Qwen4-35B-A3B-Caldera/tree/de932e8ec844d1f9bafbe58a927ca2dcc5096db8). Check the exact layout and dependencies in the [launcher guide](LAUNCHER.md).
2. Extract or clone this repository into a new subfolder of the installation. Keep the original launcher and settings. Finish any game or competing inference workload.
3. Double-click a start shortcut. First launch verifies the model. Once ready, the launcher opens [local chat](http://127.0.0.1:28746/). Use **Show key.cmd** if the local page asks for a key. Keep the key on this PC.
4. Use **Stop.cmd** before switching profiles, returning to the original launcher or starting a game. Closing the browser by itself leaves the server running.

If the launcher refuses to start, read the memory or GPU message. Phoenix never silently selects a smaller context. If a second, unrelated chat starts slowly, Caldera may need to reread the full prompt. Keep the previous messages unchanged for the best chance of reusing context.

## Why a companion

On this machine an extra host copy of a long conversation nearly exhausted Windows commit headroom. Caldera exposes settings that prevent it. Phoenix sets the minimum conversation parking length above the entire supported context, limits the resident expert budget, keeps one active request and monitors commit headroom. No driver, pagefile or engine change is required.

See [benchmark instructions](BENCHMARK.md), [comparison data](comparison.csv) and [component notices](NOTICE.md). Downloads, engine, model, GPU runtime and local credentials stay outside this repository.
