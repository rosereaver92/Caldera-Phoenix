# Compact prefill experiment for Qwen4 A3B

This optional source patch targets a separate Caldera checkout. The normal Phoenix launcher continues to use your installed engine. Keep your existing setup intact. The patch contains no executable, model, credentials or runtime libraries.

## What was measured

A Windows machine with an RX 9070 XT (gfx1201), 32 GB RAM and the Qwen4 35B A3B STQ 3-bit pack ran three pairs of synthetic requests. Each request had over 1,044,000 new input tokens, with no prompt reuse. The answer matched byte for byte within each pair. The two configurations scored 56/60 each. Neither achieved 20/20 in under 600 seconds on any of the three tests.

| Configuration | Chunk cap | Expert RAM budget | Median read tokens/s | Median answer tokens/s | Median request |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 8,192 | 0.5 GiB | 1,091.7 | 59.2 | 960.312 s |
| Compact | 16,384 | 1.0 GiB | 1,405.2 | 60.4 | 746.750 s |

The 22.2% reduction in elapsed time compares **whole configurations**. Both used a 1,048,576-token window, NVFP4 KV cache, DFlash2 and the same weights. Expert placement included file-backed weights. The timer includes answer generation and excludes loading the model. Power limit was not recorded. Three synthetic pairs on one machine cannot establish general quality equivalence or isolate a kernel speedup.

## What the patch does

- Groups consecutive compatible STQ experts for processing. A change of format or a break in the staged sequence ends the group.
- Reduces temporary activation storage on the supported A3B route. The layout, dispatch, gather and product code must change together. Link checks and runtime guards reject unsupported compact paths.
- Adds the attention-path diagnostic from the measured variant. The alternative depth algorithm stays disabled.
- Applies four definitions only to the six relevant C++ files. The CMake integration requires HIP, qwen4exp alone and gfx1201 alone.

The benchmark used the earlier **grouptightprobe** experiment on [Caldera bde86b0](https://github.com/yassinsolim/caldera/tree/bde86b041fc8f2fafcd383c5c481438c35274101). The original build replaced six host objects in a local archive and relinked the engine. For this release, the patch places those six sources and three headers in the pinned source tree and wires them into CMake. A separate clean upstream build was used for other experiments.

## Inspect and apply

Use Git, Python 3.10 or later and a prepared Windows HIP build environment. Start at the root of this companion repo, checked out with LF endings. Use a new directory for the Caldera checkout. Run the PowerShell commands one at a time and stop on any error. The source patch is tied to one revision.

~~~powershell
$tools = (Resolve-Path .\compact).Path
$patch = Join-Path $tools 'grouptightprobe.patch'
$check = Join-Path $tools 'verify.py'
$pin = 'bde86b041fc8f2fafcd383c5c481438c35274101'
git clone -c core.autocrlf=false --no-checkout https://github.com/yassinsolim/caldera.git ..\caldera-compact
Set-Location ..\caldera-compact
git checkout --detach $pin
if ((git rev-parse HEAD) -ne $pin) { throw 'Wrong Caldera revision' }
if (git status --porcelain) { throw 'Use a clean checkout' }
python -I -B $check base .
git apply --stat $patch
git apply --check --whitespace=error-all $patch
git apply --whitespace=error-all $patch
python -I -B $check patched .
~~~

If your companion checkout converted the patch to CRLF, use an LF checkout of the companion too. The verifier tolerates CRLF in source text. The Git patch itself is intended for an LF working tree.

## Build and check

First prepare the compiler, Windows SDK, HIP SDK, Ninja, CMake and matching ROCm libraries as required by the pinned upstream revision. Use the same toolchain options as for an unmodified build. These options select the experimental target and emit the compile database. Additional compiler and SDK paths depend on your machine.

~~~powershell
cmake -S . -B build-compact -G Ninja -DCMAKE_BUILD_TYPE=Release -DBASALT_BACKEND=HIP -DBASALT_MODELS=qwen4exp -DBASALT_HIP_ARCHES=gfx1201 -DCMAKE_HIP_ARCHITECTURES=gfx1201 -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DBUILD_TESTING=OFF
python -I -B $check patched . --compile-commands build-compact\compile_commands.json
cmake --build build-compact --target basalt basalt-device --parallel 2
~~~

Keep the new binary and its matching runtime separate. The full build is provided as a reproduction step. The patch does not install or select a profile. To reverse it in a disposable tree before making other edits, run `git apply --reverse --check $patch` followed by `git apply --reverse $patch`, then repeat the base check. Do not reuse old build artifacts after reversing.

## What was checked for this release

- The patch applied cleanly to the pinned revision. A forward and reverse test restored the original source hashes.
- The six C++ files and three headers matched the measured build inputs after line-ending normalization. The verifier also checks the additional CMake edit and the license notices.
- CMake configured successfully on Windows. The generated Ninja commands applied these definitions to exactly the six expected units.

~~~text
BASALT_PHOENIX_GROUP=1
BASALT_PHOENIX_ARENA=1
BASALT_PHOENIX_TIGHT=1
BASALT_PHOENIX_DEPTH_DIAG=1
~~~

All six modified host objects compiled. Warnings included ignored HIP return values and header warnings. The newly packaged CMake build has not been linked and run end to end here. The prior measured executable hash is a record of that earlier build. A rebuild may differ. There is no claim of upstream acceptance, independent replication, a full numerical parity suite or Linux validation.

[Provenance](provenance.json) lists the patch digest, pinned source hashes, exact recorded input hashes and measured executable hash. [verify.py](verify.py) checks only the listed files and optional compiler database. Check the full Git revision separately.

## Notices

This experimental patch is provided under the [MIT license](LICENSE). It adapts Caldera by Jesús Gulfo and contributors, derived from Basalt and Strata. The original [third-party notices](THIRD_PARTY_LICENSES) are included from the pinned revision. Preserve applicable notices when redistributing. The model and HIP runtime are separate distributions.
