# Phoenix 3.0.1 • What happened when we split the document?

On one RX 9070 XT with 16 GB VRAM and 32 GB RAM under Windows HIP, Muse Glimmer 1.5 30B Aggressive STQ kept nearly all its time saving when we restored the original memory settings. **It still cited a wrong line.** The examples below use invented documents with known answers. No personal chats are included.

Run `python -I -B verify.py` from this folder with Python 3.12. It reads [results.json](results.json) and rechecks the arithmetic, recorded scores, citation sets, timings and expected failures. It needs no GPU, network or extra packages. A successful check means those records agree. The raw documents, logs and model replies are outside this supplement, so this cannot measure the hardware again or independently grade the text.

## Same million tokens, same cache

Thanks to [u/SirRobinBlibs](https://www.reddit.com/r/LocalLLM/comments/1yx4pxy/comment/19ux29sdmz6px/) for suggesting we hold the memory settings fixed and follow the replies back to their sources.

| Muse Aggressive | Reserved window | Cache | Reader time | Values | Values with exact sources |
|---|---:|---|---:|---:|---:|
| Earlier single read | 1,048,576 | NVFP4 | 34m 49s | 16/16 | Sources not requested |
| Earlier five parts and a final answer | 262,144 | FP16 | 17m 29s | 15/16 | 15/16 |
| New five parts and a final answer | 1,048,576 | NVFP4 | 18m 02s | 16/16 | 15/16 |

All three used the same model, executable and 1,008,730 source tokens. Times exclude loading. The new read saved **16m 47s** over the single request and took 33.4 seconds longer than the earlier split. These are single observations. The prompts and reply limits varied between the single and split methods. The single read used 699 reasoning tokens and the new split used zero. The comparison cannot isolate the effect of splitting.

Both splits copied 54/54 records. One question needed lines 7,079, 50,966 and 63,707. The earlier split substituted 38,224 for 7,079. The new split cited all three plus 38,224. We kept the exact-source failure. The six client requests took 1,079.952 seconds plus 2.376 seconds of local work. The engine and API differed on generation time by 27.1–35.2 ms per call against a 1 ms tolerance. Their total difference across the six was 194.3 ms. The initial warm-up missed the tolerance too. This run failed the timing check.

## Can the reader find a late correction?

Thanks to [u/Capt_Dread0](https://www.reddit.com/r/LocalLLM/comments/1yx4pxy/comment/19uwd4jui3hs2/) for suggesting timestamps, explicit replacements, a running record and overlap between sections.

In a synthetic chat, only the original speaker could change a fact. Eight questions included a withdrawal, ambiguous references and a chain of changes. Scores show **right value / right value with exactly the required sources**, each out of eight.

| What the model saw | Gemma | Muse Aggressive |
|---|---:|---:|
| Full chat, 1,621 messages | 4 / 2 | 3 / 2 |
| Eight originals | 3 / 3 | 3 / 3 |
| Originals and related messages, 19 in all | 6 / 3 | 3 / 1 |

A visitor changed a fact without permission and Gemma accepted it. On another question it cited both corrections and chose the middle answer. The full history determined the grade even for the deliberately restricted views. This was one example in a fixed order. Request times exclude finding the messages. Keeping the originals made errors easier to audit, but exact-source scores did not improve by reopening the replies.

## A separate notebook test

| Reader | Source tokens | Window, FP16 | Pieces | Overlap target | Reader time | Quotes | Model with exact sources | Rules on copied quotes | Dated items |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Gemma | 2,007,476 | 131,072 | 17 | 1,000 | 15m 38s | 54/54 | 0/16 | 16/16 | 9/12 |
| Muse Aggressive | 1,008,727 | 262,144 | 5 | 2,000 | 17m 51s | 54/54 | 15/16 | 16/16 | 9/12 |

The times cover reading and answering, excluding startup and extra checks. These documents differ from the matched comparison above. Gemma had to read 17 pieces to cover two million tokens. It flagged two gaps and ran out of room at 4,096 output tokens with unfinished JSON. Muse chose the wrong record and logged mapped host RAM, failing the memory check. Rules worked because the invented records had IDs and version numbers. Real conversations rarely come with those fields.

In a separate sizing exercise, 512 characters on each side kept 54 of 324 test spans together. Overlap targets of 1,000 and 2,000 tokens kept 162 and 270 together, respectively. All three preserved all 54 individual records. This measured section boundaries only. It cannot establish better model recall.

A second question round using saved quotes scored 12/16 for Gemma and 0/16 for Muse. Both scored 0/4 when asked only the linked questions. A small independent Gemma restart test produced a cited answer in both file orders and correctly withheld one with missing evidence. The same model server stayed open throughout.

### Why Muse Reader and Notes stayed off the desktop

All five test sessions released their resources. The three original Reader trials failed on a reused quote, an early stop with no precise diagnosis and an invented quote. The version using line IDs selected the three relevant lines but mislabelled unrelated material. A stricter form fixed that label. It still reported that two documented facts were missing, so the reader withheld both proposed answers. Four further cases never ran live. These results apply to the experimental readers, independent of ordinary Muse chat.

## Engine and memory checks

Four selected Qwen trials on 131,281 fresh tokens scored 20/20. All 16 screening rows are in the data file, including the 19/20 results on longer inputs.

| Trial | Build | Observed chunk | Request seconds |
|---|---|---:|---:|
| s2 | Stock | 7,936 | 73.359 |
| c12 | Compact | 13,312 | 50.937 |
| c8 | Updated Caldera | 10,240 | 63.625 |
| c7 | [Tempest](https://github.com/rimuwu1/tempest/tree/435cc3041a179108574d5ada60ee7a887d11a545) with local Windows compatibility change | 1,792 | 170.063 |

These were practice runs with varying settings and background load. On a short Muse test, Tempest stalled with defaults. Disabling lazy memory allocation on the candidate let it complete a 5,067-token prompt in 6.188 seconds versus stock at 6.359 seconds. The larger Muse attempt failed the memory precheck. We kept Tempest out of the everyday launchers.

For the **three fresh structured Qwen pairs** at about 1.044 million tokens each, the following are whole-system extrema in MiB. Peaks can occur at different times. Do not add the columns.

| Profile | Peak GPU | Peak shared | Least RAM available | Least commit headroom | Desktop timeouts |
|---|---:|---:|---:|---:|---:|
| Stock | 15,442 | 5,662 | 7,359 | 13,175 | 0 |
| Compact | 15,591 | 6,270 | 7,246 | 11,502 | 0 |

A memory mapping or shared allocation alone cannot establish paging to disk. No comparison with a RAM upgrade was performed.
