# What this PC handled

One Windows 11 Pro machine with a Ryzen 7 7800X3D, 32 GB DDR5-6000, a 16 GB RX 9070 XT and an NVMe SSD. The display driver reported 32.0.32031.5009. The build used HIP 7.2.1 for gfx1201. These results apply to the tested workload and software. Any change to driver, build, model, available memory or open applications warrants a new check.

## Long documents

Each row is a single fresh, synthetic prompt. The 20 checks share one response. They cover seven keys spread from 1% through 99% of the input, six two-step questions with ordered citations, five constrained code edits and two output checks. The code checks compare exact replacement fragments and validate a fixed set of edits. They cannot establish general programming ability.

| Profile | Fresh input | Output | Checks | First text | Total | Read tokens/s | Generate tokens/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1M | 131,281 | 202 | 20/20 | 122.39 s | 125.06 s | 1,074 | 73.5 |
| 524K | 262,344 | 202 | 20/20 | 237.05 s | 238.78 s | 1,107 | 113.3 |
| 1M | 524,489 | 202 | 19/20 | 527.56 s | 529.91 s | 994 | 82.9 |
| 1M | 1,044,581 | 228 | 15/20 | 1,164.63 s | 1,167.41 s | 897 | 79.3 |
| 1M, held-out seed | 1,044,591 | 203 | 20/20 | 1,266.89 s | 1,269.77 s | 824.6 | 68.9 |

All five finished with a normal stop and retrieved all seven keys. The 524,489 and 1,044,581 token prompts reversed one citation pair. The latter also returned four full functions instead of the requested replacement fragments. The scores keep these failures. For exact work, ask for the smallest necessary edits and check every cited source and replacement.

For each of the first four rows a separate continuation test appended two messages, saved the first 40 synthetic lines locally and checked continuation through line 80. All four passed. In the largest continuation test the final request contained 1,046,246 input tokens. The engine reused 1,046,080, generated 1,160 more at 106.9 tokens/s and completed in 12.88 seconds. The earlier read took over 19 minutes. Budget for that cost when switching conversations.

The last row used a restarted Phoenix worker, the benchmark client and previously reserved seed 91067. It changes the synthetic facts and code values within the same task format. The 20 long checks passed. A separate short facts request on this seed scored 29/30, missing the latest dated correction. That makes the combined client exit code 1. Reproduce with `python -I -B bench.py facts long --tier 1048576 --seed 91067 --home .. --deps ..\deps`. These two long samples do not establish a general accuracy rate.

The full maximum session reached sampled lows of 5,073 MiB available RAM and 4,153 MiB Windows commit headroom. During its first long request we sampled up to 15,154 MiB dedicated GPU memory and 7,268 MiB shared. The largest gap between visible text fragments on that request was 110 ms. There were no sampled page-outs or failed desktop shell pings during the request. A shell ping cannot measure the user's experience in an editor, a call or a game.

## What drafting changed

We restarted the worker for every arm in three A–B–B–A blocks. Both used the same 1M setting, 0.5 GiB expert budget, NVFP4 KV, direct table reads, one slot, temperature zero, reasoning off and no conversation parking. A disabled drafting. B used DFlash 2 with `spec=8`. The engine automatically selected its expert placement in each arm, so the comparison includes its response to the drafter's memory footprint. OS file caches were left intact.

Each worker handled a short arithmetic check, a 30-part facts prompt, then the same structured 48-line output twice. All six runs of each arm produced identical answer strings. All 24 structured replies had the expected 48 assignments. The facts prompt scored 29/30 throughout because one substitution omitted the surrounding separators. Values below are medians with the minimum and maximum in parentheses.

| Workload | Drafting off, seconds | DFlash 2, seconds | Median generation tokens/s, off → on |
| --- | ---: | ---: | ---: |
| Facts, 234 output tokens | 7.008 (7.000–7.031) | 5.821 (5.797–5.890) | 61.65 → 90.75 |
| First 48 lines, 414 output tokens | 7.094 (7.078–7.296) | 4.016 (3.953–4.063) | 67.55 → 150.35 |
| Same 48 lines, 63 of 68 input tokens reused | 5.258 (5.250–5.313) | 2.219 (2.218–2.219) | 80.10 → 187.75 |

Drafting reduced total time to the correct 48-line result. First text on that initial request took longer, from 0.969 to 1.359 seconds. Its median 95th-percentile gap between visible fragments rose from 16 to 47 ms. Its median worst gap fell from 398.5 to 109.5 ms. Stream fragments can bundle tokens. Timings run from HTTP request to stream completion and exclude process startup, fixture construction and file verification. Generation and prompt rates come from the engine. The [48 measurements](comparison.csv) include startup time and failed assertions. High rates for patterned output should not be assumed for free-form answers.

## What went wrong during tuning

- An automatic resident allocation left only 386 MiB commit headroom early in a long read. We stopped that test. File mapping helped commit headroom but a later MTP request hit the physical memory guard. The selected 0.5 GiB expert budget retained more margin for this machine.
- With the general RAM cache at zero, the engine still copied 3,653 MiB for an outgoing 524K conversation. The guard stopped the follow-up at 652 MiB of commit headroom. The [upstream cache documentation](https://github.com/yassinsolim/caldera/blob/bde86b041fc8f2fafcd383c5c481438c35274101/docs/configuration/index.md#L209-L220) describes this separate idle-slot copy. Phoenix prevents parking using the minimum token threshold. We also changed the continuation test to append turns. The new 524K read, continued conversation and unrelated code request completed with at least 4,143 MiB of commit headroom. The two changes were tested together.
- At the 524K setting, host-streamed KV tripped the commit guard during a short sequence. INT8 KV completed but took 2.86 seconds for the first 48 lines against 2.27 with NVFP4. These were single screening runs. A smaller checkpoint pool did not show a meaningful advantage on the short test. Loading the additional n-gram table into RAM would exceed the observed margin.
- This run did not test other model weight variants, concurrent gaming, a multi-hour single chat, Linux or a second GPU. Stop Phoenix before starting a competing GPU job. Memory checks reduce risk and cannot guarantee an allocation will succeed.

## Reproduce

Use the [benchmark guide](BENCHMARK.md). On each start use `--profile .\control.json` for A or `--profile .\profile.json` for B. Run `python -I -B bench.py facts paired paired --home .. --deps ..\deps` and stop the worker before changing arms. The known facts miss produces exit 1. Run the long prompts separately with seed 617. The public client covers the scored prompts and paired sequence. The continuation, Windows telemetry, restart and recovery tests used a separate local harness. Only sanitized measurements and the portable tests are included.

| Component | Identity |
| --- | --- |
| Caldera | [bde86b0](https://github.com/yassinsolim/caldera/tree/bde86b041fc8f2fafcd383c5c481438c35274101) |
| Local Qwen-only binary SHA-256 | `362edd63f5524d289c0f580f57d35c8bcedecac4c1dceaa443ee10ead3c4732f` |
| STQ 3.000 bpw pack SHA-256 | `68764eee99973f03d2e5a1a52f89d29207b8abf6f7c2b84c7f9f8319d48b8703` |
