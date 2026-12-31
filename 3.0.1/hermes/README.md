# Five Hermes profiles on one Windows PC

Gemma handled a helper call, a correction and a cancellation that it missed before. Muse stopped writing when asked. Qwen Fast still put an old day in a heading even after finding the correct details. Check saved drafts for stale facts.

These are configuration examples and results from one machine. The five shortcuts used separate histories and a separate Status and Stop panel. Original shortcuts stayed available. The public examples omit the Windows shortcuts, local controller, passwords, personal prompts and model files. They cannot launch or stop an engine.

| Tested shortcut | Model | Window | Earlier six tasks | Selected six tasks | Automatic debugging guide |
|---|---|---:|---:|---:|---|
| Hermes Gemma Plus | Gemma 4 26B A4B | 131,072 | 3/6 in 281.64 s | 6/6 in 94.69 s | Missed |
| Hermes Muse Plus | Muse Glimmer 1.5 30B | 262,144 | 5/6 in 273.99 s | 6/6 in 263.92 s | Passed |
| Hermes Muse Aggressive | Muse Glimmer 1.5 30B Aggressive STQ | 1,048,576 | — | 6/6 in 221.83 s | Passed |
| Hermes Qwen Fast | Qwen4 35B A3B STQ 3-bit | 1,048,576 | — | 5/6 in 210.74 s | Passed |
| Hermes MiniCPM5 | MiniCPM5 15B A2.5B Unbound Q4_K_M | 163,840 | — | 6/6 in 97.27 s | Missed twice, passed when named |

Times sum six tasks including failed attempts, excluding server startup. Mini ran in two sessions. This small exercise compares task completion. It cannot establish general speed or accuracy. The earlier column uses original task settings on the test PC. The 3.0 research prototype already demonstrated the simpler Gemma helper. This release tested it in a dedicated profile.

## Try the examples offline

Run these commands from this directory using Python 3.10 or later.

~~~sh
python -I -B profile_example.py gemma
python -I -B test_profiles.py
~~~

1. Choose `gemma`, `muse`, `aggressive`, `qwen` or `mini`. The script prints a JSON fragment for a custom Hermes chat completions provider. [profiles.json](profiles.json) lists the aliases and ports. The tested Qwen Fast server used Compact with NVFP4, automatic prefill up to 16,384, 1.0 GiB resident budget and DFlash2 with spec 8.
2. To adapt a fragment, create a fresh isolated Hermes home. Merge the relevant fields into its config and supply authentication through the local provider's own secure mechanism. Verify model, port, context, available tools and permissions against the running server. Use one model at a time. The fragment selects a single local helper with manual approvals and no provider fallback. Review auxiliary services and external tools separately.
3. Only Gemma enables a plugin by default. Qwen Fast was tested with its experimental helper disabled. For Gemma, or to try the Qwen helper separately in an experiment, copy the corresponding folder from [plugins](plugins) to the isolated home's `plugins` directory. Set `PHOENIX301_ROOT` to the absolute parent of these homes, `PHOENIX301_PROFILE` to the exact profile name from [profiles.json](profiles.json) and `HERMES_HOME` to the root joined with that name. The examples verify these paths, alias and loopback endpoint before changing a request. Gemma simplifies the Desktop helper schema to one goal. The optional Qwen plugin adds a reminder to write tools for an explicit replacement. Neither plugin performs a write. These public path checks were adapted and tested offline. The live runs used the local installation.
4. To compare the instruction change, use the synthetic [dispatch fixture](dispatch.json). Start each task with slip A. For correction, switch to B and deliver the update while the helper is checking A. For cancellation, deliver the stop message at that same point. Use disposable local test tools. Check actual calls, receipts, saved content and the reply. Require the correct lookup, 1,702 jars, one sourced draft, a helper that actually reads the seal, an updated draft with no old facts and zero writes after cancellation. The fixture's `fix` is the additional instruction used in the after arm. Other profile changes also apply, including a three-iteration helper limit on regular Muse.

The [76 recorded cases](tasks.csv) include repeats, failures and one retired run. Session 3 repeats three Gemma tasks and probes guide selection. Session 4 stopped early before the first Aggressive deadline. Session 5 contains the retry. Session 6 measures an experimental Qwen Helper, which stayed at 5/6. A separate revision exercise improved from 3/4 to 4/4 with simulated saves. Qwen Fast used the before arm in sessions 7–9. The arm identifies the instruction condition, independent of engine build. The offline tests recheck the table scores and exercise plugin behavior with mock requests. They do not run Hermes.

Each selected route passed a restricted public tutorial search. This tests one fixed search, without arbitrary web access or private uploads. The Windows launch checks verified the selected window and model, interruption, restart and cleanup. A command-line agent checked an empty task list in the same profile. No automated chat was typed into Desktop.

### What did the desktop checks cover?

The local Status and Stop panel checks which process owns each server. Two early Mini launches failed the ownership check. Both exited without proving a managed stop. The revised controller passed 42 offline ownership tests and 37 routing and rollback tests, including reused process IDs and altered paths. The final panel readback showed five idle routes. That readback did not click Stop. These tests cover the local controller and are separate from the four portable example tests here.

## Can the agent see a million tokens?

Each direct test inserted 1,000,000 generated user tokens in memory. The local server counted the full prompt with instructions and tools. Both models found three identifiers in order with zero cached tokens.

| Model | Full prompt | Model call | Hermes task |
|---|---:|---:|---:|
| Qwen Fast | 1,009,797 | 585.860 s | 595.218 s |
| Muse Aggressive | 1,009,523 | 2,036.656 s | 2,046.390 s |

Qwen took 610.250 seconds including startup and cleanup. Those intervals overlap. Finding three markers is a limited test. The installed attachment parser included all three markers in a 620,576-character control but none in either million-token file. It returned a notice and path. Check quotations from the beginning, middle and end before relying on a pasted archive.

### MiniCPM5 and the corrected date

In a separate 262,144-token Q8_0 window, Mini found all four answers on three small prompts of 4,196, 4,206 and 4,193 fresh tokens. At 31,806 tokens it took 12.625 seconds and got three seals right but kept April 11 after a correction to April 26. That stopped expansion. A different lookup had passed at 194,774 tokens. At 260,350 and 255,950 tokens two further trials used up 1,536 and 4,608 reply tokens respectively with no visible text in 483.591 and 547.973 seconds. These tests establish no hard limit. The 163,840 setting is a configured window. We did not validate a full-length Hermes task at that limit.

## How far did the writing tests get?

These separate synthetic story trials counted visible tokens. Each single reply aimed for 4,096. The draft column adds accepted chapters from multiple independent calls. A reordered brief put the previous ending before the next assignment.

| Model | Brief | Single reply | Visible tokens/s | Saved draft | Chapters | Reason the next chapter failed |
|---|---|---:|---:|---:|---:|---|
| Gemma | Earlier | 1,432 | 109.285 | — | — | — |
| Gemma | Original | — | — | 0 | 0 | Late handoff missing |
| Gemma | Reordered | — | — | 12,653 | 7 | Repetition |
| Muse | Original | 2,853 | 39.627 | 13,939 | 7 | Missing outgoing code |
| Muse Aggressive | Original | 1,532 | 29.879 | 11,180 | 8 | Incoming code too late |
| Qwen | Earlier | 1,543 | 73.573 | 3,061 | 1 | Station and departure |
| Qwen | Reordered | 4,344 | 86.942 | 2,237 | 1 | Invalid handoff |
| MiniCPM5 | Earlier | 1,811 | 209.961 | 1,990 | 1 | Invalid handoff |
| MiniCPM5 | Reordered | 6,144 | 213.982 | 9,472 | 6 | Obsolete and cancelled codes |

No single reply passed the entire 4,096-token test. The longer Qwen reply failed quality checks and Mini exhausted its request budget. On the four extended drafts, only 3 of 28 accepted chapters met the requested 1,800–2,400 words. None reached 16,384 cumulative tokens. No 64K or 128K output was verified.

In a separate Muse window test, pausing and resuming took a draft from 861 to 4,212 tokens. Repeated 12-word spans rose from 10.7% to 25.3% after adding a continuity instruction. A penalty trial had 0.30% repetition but stopped at 4,035 tokens with a failed resume. The optional Writer shortcut stayed out of the release.
