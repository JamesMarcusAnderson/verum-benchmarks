# How to reproduce any result

## Prerequisites

- Linux x86_64, gcc or clang, `make`, `/usr/bin/time` (GNU time), `sha256sum`.
- No GPU is needed or used. CPU only.
- If GNU time is missing (`/usr/bin/time not found`), install it from
  the distribution packages first (`apt-get install time` — GNU time
  1.9 was installed this way on 2026-12-02 before the runs below).
- Use the `--cpu` path for measurement, NOT `--benchmark`: `--benchmark`
  requires the specializer to compile the model, and the specializer
  refuses these models on this VM ("no GPU dispatch exists for weight
  type q5_0"). `--cpu` is the standalone CPU inference path and the
  same path the Nov 17 verification used.

## Step 1 — Build the engine from a fresh clone

```sh
git clone https://github.com/JamesMarcusAnderson/Verum-Bespoke-Singularity.git /tmp/vbs-fresh
cd /tmp/vbs-fresh
git rev-parse HEAD        # record this hash in every result
make                      # produces the engine binary; see the engine repo's
                          # README for its build requirements
```

Never build from the local tree at `~/workspace/Verum-Bespoke-Singularity` —
it is orphaned (remote is 29+ commits ahead). Never push from it either.

## Step 2 — Confirm the engine's flags

```sh
./verum-slice --help
```

Note the exact flags for generation / benchmarking and the timing lines the
binary prints. The harness passes the engine invocation through, so use the
flags the built binary actually supports. For measurement use `--cpu`
(see Prerequisites): it prints a timing line to stderr of the form
`cpu: load 0.071s (...), prefill 16 tokens in 0.508s (31.5 tok/s),
generated 64 tokens in 2.660s (24.1 tok/s)`.

## Step 3 — Re-run one row (one model, 3 repetitions)

Exact commands used for the 2026-12-02 measurements (prompt: chat-template
2+2, 16 prompt tokens as measured, 64 generated tokens, greedy):

```sh
cd verum-benchmarks
chmod +x bench/run_bench.sh
./bench/run_bench.sh /tmp/vbs-fresh/verum-slice \
  /path/to/SmolLM-135M-Instruct.Q8_0.gguf \
  results/ 15 64 4 \
  --cpu --tokenizer /path/to/tokenizer.json \
  --prompt $'<|im_start|>user\nWhat is 2+2?<|im_end|>\n<|im_start|>assistant\n' \
  --tokens 64 /path/to/SmolLM-135M-Instruct.Q8_0.gguf
# same command with Q4_K_M.gguf for the other row
```

That writes `results/YYYY-MM-DD-SmolLM-135M-Instruct.Q8_0-run{1,2,3}.log`,
each containing the full command line, model and binary SHA-256, hardware,
and the engine's raw output plus GNU time's peak RSS and wall time.
(The harness was invoked with prompt-tokens 15 from the Nov 17 token
list; the engine reports 16 prefill tokens in every run — the trailing
newline adds one token. The table uses 16.)

## Step 4 — Verify the model

```sh
sha256sum /path/to/SmolLM-135M-Instruct.Q4_K_M.gguf
# expect 4e5042ffdf8aa6edb75f2b13177c124a01f411bc7289f9aa14be16b47acac5bb
sha256sum /path/to/SmolLM-135M-Instruct.Q8_0.gguf
# expect 76520babb0daebccb6e17d2f38504ece61356a0ca958d8e8795ef4d23c23c1f0
```

## Step 5 — Compute the table row

From the three logs for a model, take the engine's reported prompt
tokens/sec and generation tokens/sec per run, and GNU time's
`Maximum resident set size` and `Elapsed (wall clock) time`. Report the mean
and the range (min–max) across the three runs. Startup time is time to first
token as reported by the engine, or wall time to first output line if the
engine does not report it — state which one in the log.

No number goes in `README.md` without its three raw logs in `results/`.
