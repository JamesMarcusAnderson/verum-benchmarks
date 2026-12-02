# results/

Raw run logs for every number in `README.md`. One log per run, named
`YYYY-MM-DD-<model>-run<N>.log`, containing the full command line, binary
and model SHA-256, hardware, and the engine's raw stdout/stderr plus GNU
time's peak RSS and wall time.

## 2026-12-02 — environment record

See `2026-12-02-environment.txt` (hardware, OS, compiler).

## 2026-12-02 — measured: 6 runs, 6/6 clean

Built the engine from the fresh clone (`/tmp/vbs-fresh`, commit
`5e4dabe0df7d23daf256c47d9ec987eaa5284b0a`): `make` exit 0, all three
artifacts produced, model-free self-checks pass. Binary SHA-256
`ec6c4bd7c4ffcec078f1212a994fc185e81a418edb5c3f359a716085ff14d8bf`.

- `2026-12-02-SmolLM-135M-Instruct.Q8_0-run{1,2,3}.log` — `--cpu`,
  chat-template 2+2 prompt (16 tokens), 64 generated tokens.
  Prompt 30.77 (28.90–31.90) tok/s; generation 24.80 (24.10–25.20)
  tok/s; peak RSS 176,365 KiB mean; startup 0.58 s mean; wall
  3.11–3.25 s.
- `2026-12-02-SmolLM-135M-Instruct.Q4_K_M-run{1,2,3}.log` — same
  prompt and settings. Prompt 30.80 (26.60–33.20) tok/s; generation
  25.23 (24.90–25.60) tok/s; peak RSS 246,407 KiB mean; startup
  1.33 s mean; wall 3.80–3.98 s.

Correctness check (not a table row): the France prompt
(`What is the capital of France?`, chat template) on the fresh build
reproduced the verified Nov 17 answer exactly — "The capital of
France is Paris." — Q8_0, prefill 14.7 tok/s, generation 24.1 tok/s
(7 tokens, EOS stop). Generated text is byte-identical across all 3
runs per model (deterministic greedy decoding, verified by hash).
User time ≈ wall time in every run: the CPU path is single-threaded.

Notes: the harness was invoked with prompt-tokens 15 (Nov 17 token
list) but the engine reports 16 prefill tokens in every run — the
trailing newline in the prompt adds one token; the table uses 16.
`--benchmark` mode was not used (it requires the specializer, which
refuses these models: "no GPU dispatch exists for weight type q5_0").
GNU time was not installed on this VM and was installed from the
distribution packages (`apt-get install time`, GNU time 1.9) before
the runs. The `summarize.py` parser was fixed the same day (see
README Methodology) after it misread the prefill rate as the
generation rate; table numbers were recomputed with the fixed parser
and cross-checked against the raw lines by hand.
