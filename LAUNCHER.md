# Phoenix for Caldera on Windows

## Launch and stop

1. Use a trusted Windows Caldera installation with the Qwen4 STQ pack and the files below. Place this directory directly under the installation folder, or set `CALDERA_HOME` for the current shell. The launcher checks `--home`, then `CALDERA_HOME`. With neither set, only the script directory and its parent are searched.
2. Double-click **Start.cmd** for the main profile or **Start fallback.cmd** for the adjacent `fallback.json`. The first start hashes the model. Allow time for Caldera to load. The browser opens [local chat](http://127.0.0.1:28746/) once the worker owns the listener and reports the expected model, context and authentication. Opening the same profile again returns to the running session. A different profile requires **Stop.cmd** first.
3. If prompted, open **Show key.cmd**, copy the value from Notepad into the local page and close Notepad without editing. Treat the key as private. The API base is `http://127.0.0.1:28746/v1` and the model ID is `qwen4-35b-a3b-stq`.
4. **Status.cmd** shows the context limit and the highest input count documented in the profile. Closing the browser leaves the server running. Finish the current response and use **Stop.cmd** to release the model. Stop interrupts an in-flight request. Start again to change profiles.

## Requirements

Use Python 3.12+ with Caldera's dependencies, including psutil. The command files try the user installation of Python 3.12, then Python on PATH. The launcher expects GPU 0 to be the intended AMD card. Check this against the device order of your build. The defaults target one RX 9070 XT on Windows. No model, HIP binaries, private keys or drivers are included.

- The Caldera folder contains `src/serve/server.py`, `src/bin/basalt.exe`, the matching HIP runtime, and `models/Qwen4-35B-A3B-STQ-3.000bpw-16GB.basalt`. The [pinned pack](https://huggingface.co/yassinsolim/Qwen4-35B-A3B-Caldera/tree/de932e8ec844d1f9bafbe58a927ca2dcc5096db8) is 28,514,016,766 bytes. The matching [Caldera revision](https://github.com/yassinsolim/caldera/tree/bde86b041fc8f2fafcd383c5c481438c35274101) uses a Qwen-only HIP build targeting gfx1201.
- Set `CALDERA_DEPS` for a separate Python dependency directory. The launcher also checks `deps` under the Caldera folder and the older Caldera-Huihui user installation. Set `CALDERA_ROCM` for a custom HIP root. Otherwise the worker uses `tools/rocm` under Caldera or the older installation. These paths are trusted local executable code.
- Work from a normal Windows desktop session with access to Windows GPU performance counters. If available memory or GPU occupancy cannot be verified, resolve the measurement issue before retrying. No permissions need to be changed by the launcher.

## Profiles and reproducibility

The explicit `--profile` argument wins. The next choices are `profile.json` next to this script and then `profile.json` under the Caldera folder. Use the same interpreter, script location and Caldera folder for Start, Status and Stop. For example, from the companion directory in PowerShell, with Caldera installed in the parent directory:

```powershell
.\Start.cmd --home .. --no-browser
.\Status.cmd --home ..
.\Stop.cmd --home ..
& '.\Start fallback.cmd' --home .. --no-browser
.\Stop.cmd --home ..
```

For a separate profile, pass `--profile .\candidate.json` to Start. Stop a running worker before comparing profiles. Passing `--rehash` on a cold start forces a fresh SHA-256 check. Otherwise a successful first verification is cached locally by location, file identifier, size, modification time and expected digest. Rehash after an untrusted file change.

The profile is a JSON object. Set `engine` to `current`. Use `max-context` between 131072 and 1048576. An input needs room for instructions and its reply. A configured context is only a limit. Set `demonstrated-input` to the actual prompt token count from a verified response on that profile, or omit it for an unknown value. This field is a manual evidence label. The launcher does not measure it.

These profile limits apply to this companion. The pack and engine revision can impose additional restrictions. An accepted value may still exceed available memory.

| Field | Accepted settings |
| --- | --- |
| `kv` | `int8`, `nvfp4`, `q4_0`, `k8v4`, `k8v5` |
| `kv-resident` | 0 or 20480 through the context limit. Use 0 for `k8v4` and `k8v5`. |
| `spec`, `drafter` | 0–8, up to 32 with explicit `dflash2`. The other supported drafter is `mtp`. |
| `prefill` | 1–65536, `auto`, `auto:8192`, `auto:16384`, `auto:32768` or `auto:65536` |
| `ram-reserve-mib`, `vram-reserve-mib` | 2048–131072 and 700–16384 respectively |
| `checkpoint-pool-mib`, `prompt-cache`, `prompt-cache-root` | 0–32768 MiB, 0–64 checkpoints and 0 through the context limit respectively |
| `resident-budget-gib`, `mmap-experts` | Positive budget up to 128 GiB or mapped experts enabled with `true`. Use one at a time. |
| `reasoning-effort` | `none`, `low`, `medium`, `high`, `xhigh` or `max` |

One slot, direct n-gram reads, loopback binding, key authentication and disk conversation cache off are fixed. Debug and request logging are never enabled by this launcher.

## Operational limits and recovery

Caldera can park an idle slot's conversation in RAM even when the general cache budget is zero. Phoenix passes `--conversation-cache-min-tokens 1048577`, above the largest supported context, to prevent that additional allocation. Keep the previous messages intact when asking a follow-up. Rewriting the beginning of a long prompt or switching chats can require another full read. Save important work separately before stopping the server.

Start checks both available physical RAM and Windows commit headroom before loading the model. The measured full-profile workload used roughly 14 GiB of physical RAM and 20.7 GiB of commit. The following minimums leave some room for the desktop.

| Context limit | Available physical RAM | Commit headroom |
| --- | ---: | ---: |
| 131,072 through 524,288 tokens | 15,500 MiB | 20,000 MiB |
| 524,289 through 1,048,576 tokens | 17,000 MiB | 23,000 MiB |

- Available RAM must also meet the requested RAM reserve plus 4096 MiB. Start defers when a known competing engine or game is present, any measured GPU engine is at least 70% busy, or an adapter has at least 4096 MiB dedicated memory in use. These checks cannot predict every later allocation. If the main profile exceeds available memory, use **Start fallback.cmd** once its requirements are met.
- Keep several GiB of available RAM and Windows commit headroom throughout the session. Commit measures how much more memory Windows can promise to applications. A desktop can still show free RAM while its commit limit is nearly exhausted. Select the largest profile that repeatedly leaves that margin under your usual workload. Keep Caldera's own RAM and VRAM reserves enabled.
- While the worker runs, it samples system commit headroom every half second. Three consecutive samples under 1450 MiB, one under 980 MiB, or a failed measurement request a graceful shutdown of that worker. **Status.cmd** shows the reason. This protection depends on timely scheduling. An allocation can still fail between checks.
- After an automatic stop, free memory and use a smaller verified profile if available. On startup failure, check `runtime/phoenix/.cache/basalt` under Caldera for its local engine diagnostic. Keep diagnostics private. The companion does not capture chat transcripts and does not write raw server output. The local UI may keep browser data.
- The key and controller state stay under `%LOCALAPPDATA%\Caldera-Qwen4`. A previous key is reused. The worker identity includes the executable, launcher, home directory, process ID, creation time and per-launch ID. A stale record does not grant control over a different process. Stop never kills by name. A busy port belonging to another process blocks startup.
- If you press Ctrl+C while a new worker loads, or its health checks fail, Start requests a graceful stop using that worker's unique ID. It waits up to 60 seconds for exit. If shutdown remains pending, check **Status.cmd** before retrying. An already running session is left alone.
- **Rollback** — stop the Phoenix worker, confirm it has exited and start the original Caldera launcher. Keep the original binaries, profiles and key. Do not run the two servers on the same port. This companion creates no scheduled tasks and changes no global system settings.

## Offline checks

Run `python -I -B test_launcher.py -v`. The Windows tests exercise the CLI start, status and stop sequence with `--no-browser` and a real temporary Python child. They substitute an inert target and simulate GPU, port and readiness checks. No model, HTTP listener or live API request is involved. Other fixtures cover the fallback shortcut, profile switching, memory thresholds, profile restrictions, integrity checks, competing processes, low commit, readiness and stale worker records.
