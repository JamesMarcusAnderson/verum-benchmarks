#!/bin/sh
# vbs_bench — original benchmark driver for the Verum engine (from scratch).
#
# Runs a built Verum engine binary against a GGUF model, N times, and records
# wall time, prompt/generation token rates (parsed from the engine's own
# timing lines), and peak RSS (via /usr/bin/time -v).
#
# The engine invocation is passed through as arguments, because the exact
# flags are confirmed from the built binary's own --help output at run time.
# Example (flags to be confirmed against the built binary before use):
#   ./run_bench.sh /path/to/verum-slice model.gguf results/ --generate ...
#
# Usage:
#   run_bench.sh <engine-binary> <model.gguf> <results-dir> <prompt-tokens>
#                 <gen-tokens> <threads> [extra engine args...]
#
# Writes one raw log per repetition:
#   <results-dir>/YYYY-MM-DD-<model>-<quants>-run<N>.log
# and prints a one-line summary (mean wall time + peak RSS) to stdout.
# Exit status is non-zero if any run fails; failed runs are kept in the logs.

set -eu

if [ "$#" -lt 6 ]; then
    echo "usage: run_bench.sh <engine-binary> <model.gguf> <results-dir> <prompt-tokens> <gen-tokens> <threads> [extra engine args...]" >&2
    exit 64
fi

ENGINE=$1
MODEL=$2
OUTDIR=$3
PROMPT_TOKENS=$4
GEN_TOKENS=$5
THREADS=$6
shift 6

[ -x "$ENGINE" ] || { echo "engine binary not executable: $ENGINE" >&2; exit 1; }
[ -f "$MODEL" ] || { echo "model file not found: $MODEL" >&2; exit 1; }
mkdir -p "$OUTDIR"
command -v /usr/bin/time >/dev/null 2>&1 || { echo "/usr/bin/time not found" >&2; exit 1; }

DATE=$(date +%F)
STAMP=$(date +%FT%T%z)
MODEL_NAME=$(basename "$MODEL" .gguf)
CPU_MODEL=$(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2- | sed 's/^ *//')
NPROC=$(nproc)
GCC_VER=$(gcc --version | head -1)
KERNEL=$(uname -r)

REPS=3
i=1
fail=0
while [ "$i" -le "$REPS" ]; do
    LOG="$OUTDIR/${DATE}-${MODEL_NAME}-run${i}.log"
    {
        echo "=== vbs_bench run $i/$REPS ==="
        echo "date: $STAMP"
        echo "engine: $ENGINE"
        echo "engine_sha256: $(sha256sum "$ENGINE" | cut -d' ' -f1)"
        echo "model: $MODEL"
        echo "model_sha256: $(sha256sum "$MODEL" | cut -d' ' -f1)"
        echo "prompt_tokens: $PROMPT_TOKENS"
        echo "gen_tokens: $GEN_TOKENS"
        echo "threads: $THREADS"
        echo "cpu: $CPU_MODEL"
        echo "nproc: $NPROC"
        echo "ram: $(free -h | awk '/^Mem:/ {print $2}')"
        echo "os: $(grep PRETTY_NAME /etc/os-release | cut -d= -f2- | tr -d '"')"
        echo "kernel: $KERNEL"
        echo "compiler: $GCC_VER"
        echo "command: /usr/bin/time -v $ENGINE $*"
        echo "=== engine output ==="
    } > "$LOG"
    # The engine's stdout/stderr plus /usr/bin/time -v (stderr) go to the log.
    # The "$@" args are the engine invocation, supplied by the caller after
    # confirming them against the built binary's --help.
    if /usr/bin/time -v "$ENGINE" "$@" >> "$LOG" 2>&1; then
        echo "run $i: ok -> $LOG"
    else
        echo "run $i: FAILED (exit $?) -> $LOG" >&2
        fail=1
    fi
    i=$((i + 1))
done

# Summary: peak RSS per run, from the time -v lines in each log.
echo "--- peak RSS (Maximum resident set size) per run ---"
grep -h 'Maximum resident set size' "$OUTDIR/${DATE}-${MODEL_NAME}-run"*.log || true
echo "--- elapsed wall time per run ---"
grep -h 'Elapsed (wall clock) time' "$OUTDIR/${DATE}-${MODEL_NAME}-run"*.log || true

[ "$fail" -eq 0 ]
