# verum-benchmarks

Reproducible CPU benchmarks for [Verum-Bespoke-Singularity](https://github.com/JamesMarcusAnderson/Verum-Bespoke-Singularity) (Verum), a pure-C11 LLM inference engine. Every number here comes from a real run on stated hardware, with the raw log kept in `results/`. No estimated, copied, or invented numbers.

## Status: measured 2026-12-02 — real numbers, 3 runs per model

The engine was built from a fresh clone of the remote
(commit `5e4dabe0df7d23daf256c47d9ec987eaa5284b0a`, 2026-11-25,
version `v0.10.0`), built clean (`make`, exit 0; model-free self-checks
pass), and run on this VM. The numbers below come only from the raw logs
in `results/` — 6 runs, 6/6 clean, no failures.

Measurement path: `./verum-slice --cpu` (the standalone CPU inference
path). The `--benchmark` mode was NOT used: it requires the specializer
to compile the model, and the specializer refuses these models on this
VM ("no GPU dispatch exists for weight type q5_0"). The `--cpu` path
needs no specialization and is the same path the Nov 17 verification
used to reproduce real inference. A smoke test with the verified prompt
(`What is the capital of France?`, chat template) reproduced the
verified answer exactly: "The capital of France is Paris."

Prompt for all benchmark runs (chat template, greedy decoding,
temperature 0, seed 12345): `<|im_start|>user` + newline +
`What is 2+2?` + newline + `<|im_end|>` + newline +
`<|im_start|>assistant` + newline — **16 prompt tokens as measured**
(the harness was invoked with 15 from the Nov 17 token list; the
trailing newline adds one token — the engine reports 16 in every run).
64 tokens generated per run. Generated text is byte-identical across
all 3 runs per model (deterministic greedy decoding, verified by hash).
User time ≈ wall time in every run: the CPU path is single-threaded;
the "threads: 4" in the log headers is the vCPUs available, not the
threads used.

## Results (measured 2026-12-02, mean and range across 3 runs)

| Model | Quant | Prompt tok/s (mean, range) | Generation tok/s (mean, range) | Peak RSS | Startup to first token | Runs |
|---|---|---|---|---|---|---|
| SmolLM-135M-Instruct | Q4_K_M | 30.80 (26.60–33.20) | 25.23 (24.90–25.60) | 246,407 KiB (240.6 MiB) | 1.33 s (1.24–1.46) | 3 |
| SmolLM-135M-Instruct | Q8_0 | 30.77 (28.90–31.90) | 24.80 (24.10–25.20) | 176,365 KiB (172.2 MiB) | 0.58 s (0.55–0.60) | 3 |

Startup to first token = model load time + prefill time, from the
engine's own timing line. Peak RSS is GNU time's maximum resident set
size; wall time per run was 3.80–3.98 s (Q4_K_M) and 3.11–3.25 s
(Q8_0) for 16 prompt + 64 generated tokens. Q4_K_M load is slower
(0.76–0.86 s vs 0.04–0.07 s) because it converts 211 tensors to Q8_0
at load, as documented in the Nov 17 verification.

Engine commit: `5e4dabe0df7d23daf256c47d9ec987eaa5284b0a` (remote, 2026-11-25).
Engine binary SHA-256: `ec6c4bd7c4ffcec078f1212a994fc185e81a418edb5c3f359a716085ff14d8bf`
(same binary for all 6 runs; recorded in every log header).
Hardware: AMD EPYC 9D25 126-Core Processor, 4 vCPUs available, 7.7 GiB RAM,
Ubuntu 24.04.5 LTS, gcc 13.3.0. Date: 2026-12-02. See
`results/2026-12-02-environment.txt` for the full record.

## Models (provenance, verified 2026-12-02)

Test models already on disk from the v0.10.0 verification (Nov 17, 2026).
No multi-GB models were downloaded for this repo.

| File | Size | SHA-256 |
|---|---|---|
| SmolLM-135M-Instruct.Q4_K_M.gguf | 105,453,984 bytes | `4e5042ffdf8aa6edb75f2b13177c124a01f411bc7289f9aa14be16b47acac5bb` |
| SmolLM-135M-Instruct.Q8_0.gguf | 144,810,912 bytes | `76520babb0daebccb6e17d2f38504ece61356a0ca958d8e8795ef4d23c23c1f0` |

The accompanying `config.json` identifies the base model as
`HuggingFaceTB/SmolLM-135M` (Llama architecture, 30 layers, hidden size 576,
vocab 49152). The exact download URL for these GGUF files was not re-verified
in this run; the hashes above are the identity of the files actually used.
Re-run `sha256sum` on your copies and compare before trusting a result.

## Methodology

- Fresh clone of the remote repo (never the local orphaned tree at
  `~/workspace/Verum-Bespoke-Singularity`, which is 29+ commits behind the
  remote — it is never built from and never pushed from).
- Build the engine from that clone, record the exact commit hash.
- `bench/run_bench.sh` runs the built engine binary against each model,
  3 repetitions per measurement, timing prompt processing and generation
  separately, capturing peak RSS via `/usr/bin/time -v` and startup time to
  first token. Each run's full stdout/stderr, command line, and environment
  are saved under `results/` with a dated filename.
- `bench/summarize.py` parses the engine's timing line by keyword
  ("prefill ... tok/s" vs "generated ... tok/s"). A first-match scan
  was found on 2026-12-02 to misread the prefill rate as the generation
  rate (both rates share one line) and was fixed the same day; the
  numbers in the table were computed with the fixed parser and
  cross-checked against the raw lines by hand.
- Reported numbers are the mean and range across the 3 runs. No cherry-picking.
- One command reproduces a row — see `REPRODUCE.md`.

## Honest limits

- **CPU only.** This VM has no GPU. There are no GPU numbers in this repo and
  no GPU claims of any kind.
- **This VM's hardware only.** Numbers measured on 4 vCPUs of an AMD EPYC 9D25
  with 7.7 GiB RAM do not transfer to other machines.
- **Small models only.** SmolLM-135M is a 135M-parameter test model. Nothing
  here says anything about larger models.
- **No comparisons to other engines.** No other engine was run here, so no
  comparison numbers are published. Numbers from other projects are not
  copied in.
- **Hot-swap loop:** the recursive log → generate → compile → hot-swap loop
  from v0.10.0 is timed only if the built binary exposes a measurable timing
  for it. If it cannot be measured honestly, it is left out and the reason
  is stated in `results/`.
- **Free forever.** Everything in this repo is open and free — no paywalls,
  no gated content. All code and docs are original and written from scratch.

## License

Same as the Verum engine project — see `LICENSE` if present in the parent
project; this repo's own files are released under MIT (see `LICENSE`).
