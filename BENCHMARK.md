# Reproducing Phoenix measurements

Use a trusted Windows installation with the Qwen4 35B A3B STQ pack. Start one Phoenix worker using the [launcher instructions](LAUNCHER.md). Run `bench.py` with the same Python 3.12+ interpreter as the launcher. Keep `bench.py`, `fixtures.py`, `test_bench.py` and `phoenix.py` together. Use the installed Caldera folder for `--home` and its Python dependency directory containing `psutil` for `--deps`. These directories supply executable Python code.

The following PowerShell examples assume the companion is directly under Caldera and dependencies are in its `deps` directory.

```powershell
python -I -B test_bench.py -v
python -I -B bench.py facts paired paired --home .. --deps ..\deps
python -I -B bench.py long --tier 131072 --seed 617 --home .. --deps ..\deps
python -I -B bench.py facts long --tier 262144 --seed 91067 --home .. --deps ..\deps
```

The first command uses mock streams and a word counter. It works offline without a server or a model. The benchmark commands perform real inference. Close other GPU workloads and let the worker finish loading before benchmarking. Larger requests can take a long time and substantially increase RAM and GPU memory use. Check free memory and commit headroom between trials. Ctrl+C closes this client. Use the launcher's Stop command to stop the worker.

## What runs

The client checks ownership of the current Phoenix process and each TCP connection to `127.0.0.1:28746`. The health check must report a loaded, authenticated Qwen worker with the expected context. Anonymous model discovery must return 401. Authenticated discovery must return the expected model alone. The client reads the existing local key, takes no key argument and ignores HTTP proxy settings.

Each invocation starts with a short arithmetic check. The selected tests then run in order on that worker, with temperature zero, reasoning disabled and streaming usage enabled.

- **facts** sends one prompt containing 30 checks. It requires a JSON object with exactly the expected string fields. Seed 617 is the default. Seed 91067 uses a separately worded set for confirmation. Other seeds vary selected values without rewriting the questions.
- **paired** asks for 48 consecutive numbered Python assignments. The reply must match every line in order after trimming outer whitespace and ignoring ordinary spaces beside the equals sign. A length stop fails the check. The prompt is fixed across seeds. Repeat it twice per session to compare the first request with a warm repeat.
- **long** requires an explicit tier of 131072, 262144, 524288 or 1048576. Use one of those configured contexts at least as large as the tier. A single prompt includes seven retrieval positions, six two-source questions, five constrained code repairs and two output checks. The scorer inspects known substitutions and syntax trees. It never executes model output.

The long prompt targets the smaller of the tier plus 192 and the configured limit minus 4000 tokens. This leaves room for the chat template and the 2048-token answer allowance at the ceiling. The tokenizer measures the synthetic text in bounded chunks. The server's `usage.prompt_tokens` gives the actual input including the chat template. A configured limit alone does not establish successful use of that much input.

## Reading the JSON

The client prints a summary to stdout. It omits prompts, replies, paths, keys, process identifiers, profile contents and raw diagnostics. The prompt hash lets you compare inputs across runs. The benchmark creates no chat log. Server settings and logs are managed separately by the launcher.

- `time` measures seconds from the HTTP request through the end of the stream. It excludes connection ownership checks and fixture construction. `ttft` measures seconds until the first nonempty visible text. `events` counts visible text fragments. Fragments can contain multiple tokens.
- `maxGap` and `p95Gap` describe seconds between visible fragments. The latter selects sorted index floor(0.95 × (count − 1)). Both are zero when fewer than two fragments arrive.
- `usage.prompt_tokens_details.cached_tokens` records server-reported reuse. A missing count appears as null. Keep cold and warm measurements separate. For a cold comparison, restart the worker between configurations and use the same test order, seed and tier.
- `nPass` and `scores` cover individual facts or long checks. Checks sharing a reply are correlated. `correct` scores the arithmetic and paired prompts. Check the actual input, finish reason and correctness before comparing latency.

Exit 0 means every check passed. Exit 1 means the completed tests include a score miss. Exit 2 means an argument, readiness, smoke, stream or evidence check failed. Exit 130 indicates interruption. A partial summary can contain earlier completed calls.
