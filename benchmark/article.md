# Repairing 50,000 JSON records in 37.7 ms with Blood

The first benchmark failed on row zero. All four tools could produce valid JSON. One of them turned a numeric ID into a string.

We built [brepair](https://github.com/nezirz/brepair) to clean up model responses and JSONL exports. The original question was how fast a small Blood program could repair a file. Row zero gave us a second question. Did the repaired data still mean what we expected?

![Median elapsed time for four JSON repair tools](brepair-benchmark.png)

## The bug a syntax check missed

This was the compact input that stopped the first run.

```text
{id:0,name:'Mia',active:True,items:[0,2,3,],}
```

Python json-repair 0.64.11 returned a string for the ID. Both "0" and 0 pass a JSON syntax check. A downstream system that checks numeric IDs can reject one of them.

Adding spaces after the colons and between fields made the four tools agree on our test data. We kept the original compact case in the accuracy suite. We used the spaced version for timing so that every tool had to do work that yielded the expected result.

## What we measured

We generated 50,000 lines with sequential IDs, the name Mia, a Python boolean and a three-element array whose first number varied. Each malformed row had bare keys, single quotes, a Python literal and trailing commas. A second file contained the same values as valid JSON.

Before timing a file, we ran every producer on it, parsed every output line and compared its values and types with the expected record. That covered 400,000 outputs across two workloads and four tools. We allowed differences in whitespace and object key order.

| Producer | Malformed JSONL | Valid JSONL |
|:--|--:|--:|
| brepair 0.1.0 | 37.7 ms | 15.7 ms |
| Rust jsonrepair 0.1.0 | 48.6 ms | 31.0 ms |
| JavaScript jsonrepair 3.15.0 | 245.7 ms | 219.6 ms |
| Python json-repair 0.64.11 | 3,070.7 ms | 224.1 ms |

On malformed input, brepair processed about 1.33 million rows per second. The ratios of median times were 1.29× against Rust, 6.51× against JavaScript and 81.4× against Python. The Rust comparison was the closest. Its fastest run took 48.5 ms and our slowest took 39.4 ms.

These are end-to-end results for specific tools on one machine. We started a fresh process for each run, read stdin from a local file and sent stdout to the null device. Startup, imports, line handling and serialization all count. Database writes and durable file output do not. We ran five shuffled rounds after validation, using a release build for Blood and Rust. We did not measure individual parser functions in isolation.

## How often did we recover the intended value?

We also chose 29 small examples by hand. They cover common repairs, some ambiguous inputs and a valid control. We counted a match only when the output decoded to the expected value.

| Tool | Matches | Different values | Rejected or invalid |
|:--|--:|--:|--:|
| brepair | 27 | 0 | 2 |
| JavaScript | 26 | 2 | 1 |
| Python | 25 | 4 | 0 |
| Rust | 24 | 4 | 1 |

We used these examples while developing the parser. They are a regression suite with our own expectations, too small and too familiar to establish a general accuracy ranking. For example, we expected [007] to become [7]. A product code might need to retain both zeros. brepair rejected it. It also rejected an object embedded in ordinary prose without a Markdown fence.

## Where the time goes

Valid input passes straight through after a syntax check. That preserves the original spelling of large numbers and avoids building a new object tree. On malformed input, the parser scans keys, strings and containers, writes a candidate and checks the result again. JSONL mode reads chunks and carries an unfinished record across chunk boundaries.

To see what the parser inferred, ask for a report.

```sh
echo "{items: [1, 2" | ./brepair --report
```

The output is {"items":[1,2]}. The separate diagnostic reports three edits and marks the record as truncated. The tool can close an array. It cannot tell whether a third item was lost. For imports where a wrong value has consequences, check a schema and route truncated records for review.

## Try it and reproduce the runs

[Download the native CLI or the offline WebAssembly playground](https://github.com/nezirz/brepair/releases/tag/v0.1.0). The playground runs locally in a browser. We used the native CLI for all timings.

We tested on an Apple M2 Max with macOS 27.2.1, Blood 0.0.26, Rust 1.97.1, Node.js 24.19.0 and Python 3.14.7. The [build instructions](https://github.com/nezirz/brepair/tree/v0.1.0#benchmark), [benchmark runner](https://github.com/nezirz/brepair/blob/v0.1.0/benchmark/run.py), [40 timings](https://github.com/nezirz/brepair/blob/v0.1.0/benchmark/results/runs.csv) and [all 116 case results](https://github.com/nezirz/brepair/blob/v0.1.0/benchmark/results/accuracy.csv) are public.
