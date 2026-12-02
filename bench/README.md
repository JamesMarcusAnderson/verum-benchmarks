# bench/

Original benchmark harness for the Verum engine, written from scratch.

- `run_bench.sh` — POSIX shell driver. Runs a built engine binary against one
  GGUF model 3 times, captures full stdout/stderr plus GNU time (`-v`) output
  (peak RSS, wall time) into dated raw logs in `results/`, and prints a
  per-run summary. The engine invocation is passed through as arguments so
  the flags used are exactly the ones the built binary supports — confirm
  them with `./verum-slice --help` first (see `REPRODUCE.md`).
- `summarize.py` — reads the raw run logs for one model and prints
  mean + range for prompt tok/s, generation tok/s, peak RSS, and wall time.
  It parses only the engine's own timing lines and GNU time's output; it
  never invents a number — a missing timing line is reported as missing.

Usage:

```sh
./bench/run_bench.sh <engine-binary> <model.gguf> <results-dir> \
  <prompt-tokens> <gen-tokens> <threads> [engine args...]
python3 bench/summarize.py results/2026-12-02-SmolLM-135M-Instruct.Q4_K_M-run*.log
```
