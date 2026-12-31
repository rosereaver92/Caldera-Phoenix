# A million fresh tokens with a blank answer form

**Qwen4 35B A3B STQ 3-bit, Windows HIP, RX 9070 XT 16 GB, Ryzen 7 7800X3D, 32 GB DDR5.** The goal was three complete answers with 20/20 checks each, all under 600 seconds. Neither configuration met it.

## Three new papers

| Paper | Fresh tokens | First run | Stock | Compact | Checks on both |
|---|---:|---|---:|---:|---:|
| 1 | 1,044,502 | Compact | 833.547 s | 620.735 s | 18/20 |
| 2 | 1,044,491 | Stock | 831.344 s | 622.172 s | 20/20 |
| 3 | 1,044,489 | Compact | 841.234 s | 620.391 s | 20/20 |

The median wait fell by **212.812 seconds (25.53%)**. All three pairs returned identical text. Paper 1 lost two points on questions that required following a link between records. Median prompt processing rose from 1,257.8 to 1,691.2 tokens/s. Median generation was 64.5 and 66.5 tokens/s respectively. The short replies took only a few seconds. Most of the wait was reading.

[Run table](../night/qwen.csv) · [Pair scores](../night/qwen_pairs.csv) · [Raw synthetic answers and keys](study.json) · [Memory and engine comparisons](../studies/README.md) · [Timing details](../night/README.txt)

### Repeat the measurement

1. Export the papers using the commands below. For each run start a new engine, perform a short unrelated readiness check and submit the entire corresponding structured text file as one user message. Use the order in the table. Keep answer keys outside the model's input.
2. Use the [pinned source and patch](../../compact/README.md) and check the weight and engine hashes in [study.json](study.json). Both arms used 1,048,576 context, NVFP4, DFlash2 with eight draft tokens, streaming, temperature 0, reasoning off and 2,048 maximum output tokens. Stock used prefill `auto:8192` and 0.5 GiB resident budget. Compact used `auto:16384` and 1 GiB. Observed chunks were 8,192 and 14,336. Changing several settings together prevents attributing the difference to one change.
3. Set the request's `response_format` to the [blank schema](response_format.json). It contains 19 required string fields. Score seven codes, six linked answers with ordered sources, five small edits, one complete module and one format check. A correct source can still support the wrong choice.
4. Time from sending through the final answer. Report loading, controls and shutdown separately. Record zero reused tokens, raw replies, elapsed times and failures. To pass the relative comparison Compact needed two or more wins, at least 5% less median time, no new missed checks and no earlier abort in this series. It passed that rule. The ten-minute goal remains open.

## Why use a form?

In the [first study](../README.md) the first pair returned invalid JSON. On a separate rerun of the same paper with the blank form both scored 19/20. Stock took 496.906 s and Compact took 472.937 s. Both still missed a link. That was a diagnostic on a known paper. The table above uses three fresh papers.

On extracts from the first study, six linked questions scored 18/18 across three separate short requests in 11.548 s total. Asking all questions on the extracts scored 20, 0 and 20 out of 20 in 15.687 s total. The second response broke the format. Adding the blank form on those same extracts yielded 20/20 on each in 16.703 s total. These checks exclude extraction and startup and cannot replace the full-document scores.

## Does stopping closer to one million help?

Three different synthetic papers went to Compact alone. The model read the full paper first. A [small filter](extract.py) then kept the introduction, all 19 marked records including the wrong choices, and the questions. A separate request saw only that extract. It had no first answer or key. The same form was used twice.

| Paper | Source tokens | Full answer | Extract alone | First send through review | Including preparation through review |
|---|---:|---:|---:|---:|---:|
| 1 | 1,000,083 | 17/20 in 586.837 s | 20/20 | 592.048 s | 607.085 s |
| 2 | 1,000,093 | 17/20 in 584.523 s | 20/20 | 589.524 s | 604.335 s |
| 3 | 1,000,084 | 19/20 in 584.265 s | 20/20 | 589.324 s | 604.173 s |

The first replies got **53/60**, with 11/18 linked answers correct. The extracts got 60/60 on just 920–929 input tokens each. We selected the lines using the labels designed into the test. Ordinary chat exports do not have these labels. Nothing here establishes that the full pass helped the short one. Only the first successful review qualified the two later trials. There was no matching stock run.

[All timings including release](million-followup.csv) · [Answers and scoring keys](million.json)

## Recheck offline

From the repository root with Python 3.12, run the first line to grade the saved answers and check timings. The optional second line creates a new folder with the six full documents and three extracts. Allow about 20 MB. Neither command uses the network, a GPU or a model. Token counts are the recorded counts.

~~~powershell
python -I -B 3.0.1/structured/verify_runs.py
python -I -B 3.0.1/structured/verify_runs.py --export fresh-papers
~~~

## Did the patch build twice?

The [existing patch](../../compact/grouptightprobe.patch) was built from scratch against Caldera `bde86b0`. The compact binary measured above begins with `4f6df774`. A second clean build produced a different [binary hash](rebuild.json). Its offline routing test checked 148 flags, six simulated launches and rejection of an unknown option. The separate live comparison of that rebuild with stock used 7,236 fresh tokens. Both got 5/5 with the same 54 output tokens. The saved probability rows matched at 12 forced positions. The million-token timings apply only to the earlier measured build. No binaries, toolchains or weights are bundled.
