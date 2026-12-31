CALDERA PHOENIX 3.0.1    |    ADDITIONAL BENCHMARK RESULTS

Can a home PC read a million new tokens, give the right answers and
finish in under ten minutes? These are two different tests on one PC.
Windows HIP, Ryzen 7 7800X3D, Radeon RX 9070 XT 16 GB, 32 GB system RAM.

HOW TO READ THIS WITHOUT INSTALLING ANYTHING
1. Extract the ZIP. Open README.txt in a text editor.
2. Open the CSV tables in a spreadsheet. Choose comma as the separator
   and a decimal point for numbers. Use qwen.csv for individual timings.
3. Compare the same paper in both setups. To check a median, sort the
   three times for one setup and use the middle one. Divide the time
   saved by the Stock median, then multiply by 100. For the exact rule
   use request_nanoseconds. Times in seconds are rounded.

QWEN4 35B A3B STQ 3-BIT    |    THREE PAIRS, SIX FRESH LONG REQUESTS

Setup           Median     Read/s    Reply/s    Checks    Target
Stock       833.547 s    1,257.8       64.5       58/60        0/3
Compact     620.735 s    1,691.2       66.5       58/60        0/3

Neither setup met the full target.
Compact took 25.53% less median request time. It finished sooner
on 3/3 papers. The replies matched byte for byte on 3/3 pairs.
The rule for a relative improvement passed. Newly missed checks
across all pairs numbered 0. Earlier unfinished attempts in this series
numbered 0, including 0 marked as aborted.

"Target" counts perfect 20/20 papers completed in strictly less than
600 seconds. All three must qualify. The relative improvement rule
requires at least two quicker pairs, at least 5% less median time, no
newly missed checks and no prior abort. Shared mistakes count against
the target even when the relative rule passes.

The test uses three new synthetic papers. Each setup reads each paper
once. The order was Compact then Stock, Stock then Compact, Compact
then Stock. Both get a blank 19-field JSON form with names and string
types. No answer values are supplied. Seven checks test recall, six
test linked facts, five test patches, one tests the module and one
checks the shape of the reply. A malformed reply can score zero.
This series is separate from the earlier free-form study. The papers
also changed, so the difference cannot isolate the effect of the form.

Each long request used a new model process, a short readiness check,
one user message, temperature zero, reasoning off, streaming, a 2,048
token reply limit, a 1,048,576-token window, NVFP4, and DFlash2 with
eight draft tokens. The Stock prefill limit was 8,192 and its resident
budget was 0.5 GiB. Compact used 16,384 and 1 GiB. Several settings
changed together. The table measures the two complete setups.

Read/s and Reply/s are median engine token rates. The client timer
runs from request to completed reply. Loading, readiness and follow-up
checks are separate. First text includes reading. All long requests
reported zero reused tokens. qwen_pairs.csv lists new, recovered and
shared misses by paper. qwen_summary.csv gives the two totals.

MUSE GLIMMER 1.5 30B HAUHAUCS AGGRESSIVE STQ    |    ONE DOCUMENT

Method           Window       Global KV   Elapsed     Values   With sources
Earlier single   1,048,576    NVFP4        34m 49s     16/16    Not requested
Earlier five       262,144    FP16         17m 29s     15/16    15/16
Matched five     1,048,576    NVFP4        18m 02s     16/16    15/16

Five parts meant five reads and one final answer using the notes.
The matched run failed both the timing and citation checks. It found
all 54 source records and all 16 values, but one answer cited an extra
record. The original single request did not ask for citations. No
method finished in under ten minutes.

The same source contained 1,008,730 tokens. Compare 2,089.260 seconds
for one earlier request with 1,082.328 seconds for the new five-part
reader. The observed 48.196% time saving covers the whole workflow.
It kept the model, engine, 1M memory settings and source fixed. Both
five-part runs used the same cuts, with up to 512 characters on each
side. Mixed prompts, different reply limits and reasoning still matter.
The single run used 699 reasoning tokens and allowed 8,192 reply tokens.
The two split runs used zero reasoning tokens and allowed 3,072 tokens
per extraction and 4,096 for the final answer. The earlier five-part
run also changed the window and memory format. Each method ran once.

The new reader took 1,079.952 seconds inside six requests plus 2.376
seconds of other work. Load and warm-up are separate. The two timing
sources both gave 1,031.632 seconds for reading. Reply times disagreed
by 27.1 to 35.2 milliseconds per call, including the warm-up, above
the 1 ms limit. For the six measured calls the totals were 48.222
seconds in the engine log and 48.0277 seconds at the API. Keep this
result as an observation. The original checks remain failed.

In muse.csv, elapsed_seconds includes all reader work. The two token
rates divide total submitted or generated tokens by summed API read or
reply time. Input counts include formatting, overlaps and synthesis.
They differ from the document's own token count. Cached inputs were
zero. Generated counts include any reported reasoning tokens.

LIMITS
The tests have different questions, scoring and clocks. Comparing
their scores directly would be misleading. These small synthetic
samples cannot establish general accuracy or personal document speed.
This data-only supplement lets you check the arithmetic. Regrading
the answers or rerunning inference needs the original test material
and software, which are excluded. No models or settings are installed.

TRY THE IDEA IN A CHAT APP
Write five short pages of invented notes. Give a pickup location on
page 1, change it on page 4 and add a parking zone on page 5. Ask your
local model for the current location and parking zone with page numbers.
Time one complete read. In fresh chats, ask for exact relevant lines
from one page at a time, then give those lines to a final chat. Time
all six requests together. Check the answer and each cited page against
your notes. This small exercise tests the method on your own examples.
It cannot stand in for the million-token timings above.
