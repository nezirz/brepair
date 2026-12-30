# brepair

A native Blood library, CLI and offline WebAssembly playground for repairing common JSON syntax errors in model responses and JSONL exports. No external runtime is needed for the CLI.

[Download v0.1.0](https://github.com/nezirz/brepair/releases/tag/v0.1.0) · [Benchmark article](benchmark/article.md) · [Raw results](benchmark/results)

## Try it

Download playground.html from the release and open it locally. The WebAssembly module is embedded and the page processes input entirely in the browser. The standalone browser build accepts up to 1 MiB per input.

The prebuilt CLI targets macOS on Apple Silicon. Build from source with Blood 0.0.26 or use the release executable.

```sh
blood build --release -o brepair
echo "{name: 'Mia', active: True, scores: [1,2,],}" | ./brepair --report
./brepair response.txt > fixed.json
./brepair --jsonl --report < events.jsonl > fixed.jsonl 2> diagnostics.jsonl
./brepair --strict --jsonl fixed.jsonl > /dev/null
```

The first example emits `{"name":"Mia","active":true,"scores":[1,2]}`. Use separate input and output files. Shell redirection truncates a destination before the program starts.

## Behavior

- With no path or with a dash, the CLI reads stdin. Single-document mode buffers the input. JSONL mode streams file or stdin chunks and buffers the current record. Blank lines are skipped and each output record ends with a newline.
- Valid JSON takes a fast path and keeps its spelling, whitespace, number precision and key order. The CLI adds a final newline if needed. Duplicate keys are preserved. Strict mode checks syntax only.
- Repairs include bare keys and simple bare words, single quotes, some curly quotes, Python literals, comments, missing separators, trailing commas, a single Markdown fence, unclosed strings and missing closing delimiters. Repair recursion stops beyond depth 128. Ambiguous inputs such as missing values, leading zeros and arbitrary prose can fail.
- Output passes Blood's JSON syntax check. Inferred values can still be wrong. Validate types and required fields against your own schema. Truncation can lose information. Use strict mode when inference is inappropriate.
- With --report, stderr includes a JSON object per processed record with the physical line number, edit count, truncation flag and error message. Edits count parser actions. A quoted key or stripping a fence counts as one action. Offsets refer to the trimmed candidate in bytes. I/O and decoding errors use plain stderr messages.
- Exit 0 indicates success, 1 indicates I/O failure and 2 indicates bad usage or invalid input. JSONL stops on the first failed record. Earlier records may already have been written.

## Blood API

Inside the package, call `repair(input)` and check `result.error.is_empty()` before using `result.text`. The other fields are `edits` and `truncated`. Use `valid(input)` for validation only. The parser is an independent implementation inspired by json-repair and jsonrepair. It does not aim for full API or behavioral compatibility.

## Build and test

The browser target also requires wasm-ld on PATH. Node and Python are used for tests.

```sh
blood check
blood lint
blood test --release
blood build --release -o brepair
blood build --release --target wasm32-unknown-unknown --emit cdylib -o brepair.wasm
python3 web/build.py
python3 verify.py
node web/fuzz.mjs
```

The test suite checks native and browser parity, reports, malformed UTF-8, records spanning chunks, repeated calls and 50,000 seeded random strings. The random test checks output syntax and traps, not intent.

## Benchmark

On an Apple M2 Max, 50,000 malformed JSONL records took 37.7 ms in the median of five runs. All four producers had to match the expected values for every timed input in an untimed validation pass. [Read the methodology and limits](benchmark/article.md) before extrapolating.

To reproduce, first build the CLI. Run these commands from the project root with Python, Node, npm, Cargo and Blood installed on macOS. The final command replaces the three tracked result files.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r benchmark/requirements.txt
npm ci --prefix benchmark --ignore-scripts
cargo build --release --locked --manifest-path benchmark/Cargo.toml
.venv/bin/python benchmark/run.py
```

## License

This project is licensed under the [GNU General Public License, version 2](COPYING).
