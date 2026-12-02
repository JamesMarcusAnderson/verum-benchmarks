#!/usr/bin/env python3
"""vbs_summarize — summarize raw vbs_bench run logs (from scratch).

Reads one or more raw run logs produced by bench/run_bench.sh and prints
mean + range for each metric found. Metrics come only from the logs:
  - prompt tok/s and generation tok/s: parsed from the engine's own timing
    lines. The Verum CPU path prints both rates on one line, so each rate
    is matched by its introducing keyword ("prefill ... tok/s" vs
    "generated ... tok/s"); a first-match scan would misread the prefill
    rate as the generation rate.
  - startup to first token: load time + prefill time from the same line.
  - peak RSS: GNU time's 'Maximum resident set size' line (KiB).
  - wall time: GNU time's 'Elapsed (wall clock) time' line (M:SS.ss).

A metric with no parseable lines is reported as MISSING, never estimated.
Usage: summarize.py <log1> [log2 ...]
"""
import re
import statistics
import sys

WS_RE = re.compile(r"Maximum resident set size \(kbytes\):\s*(\d+)")
WALL_RE = re.compile(r"Elapsed \(wall clock\) time.*?:\s*(\d+):(\d+(?:\.\d+)?)")
RATE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:tok/s|tokens/s|tokens/sec)", re.IGNORECASE)
# The Verum CPU path prints prompt and generation rates on ONE line:
#   cpu: load 0.071s (...), prefill 16 tokens in 0.508s (31.5 tok/s),
#   generated 64 tokens in 2.660s (24.1 tok/s)
# A first-match-only scan misreads the prefill rate as the generation
# rate, so parse each rate by the keyword that introduces it.
PREFILL_RE = re.compile(
    r"prefill\s+(\d+)\s+tokens?\s+in\s+(\d+(?:\.\d+)?)s\s*\(\s*(\d+(?:\.\d+)?)\s*tok/s\)",
    re.IGNORECASE,
)
GEN_RE = re.compile(
    r"generated?\s+(\d+)\s+tokens?\s+in\s+(\d+(?:\.\d+)?)s\s*\(\s*(\d+(?:\.\d+)?)\s*tok/s\)",
    re.IGNORECASE,
)
LOAD_RE = re.compile(r"load\s+(\d+(?:\.\d+)?)s\s*\(", re.IGNORECASE)


def parse_wall(s):
    minutes, seconds = s
    return float(minutes) * 60.0 + float(seconds)


def summarize(paths):
    prompt, gen, rss, wall, startup = [], [], [], [], []
    prompt_n, gen_n = [], []
    for path in paths:
        with open(path, errors="replace") as fh:
            for line in fh:
                m = WS_RE.search(line)
                if m:
                    rss.append(int(m.group(1)))
                    continue
                m = WALL_RE.search(line)
                if m:
                    wall.append(parse_wall(m.groups()))
                    continue
                # Engine-specific combined timing line: parse each rate
                # by its introducing keyword, plus load+prefill for
                # startup-to-first-token.
                pm = PREFILL_RE.search(line)
                gm = GEN_RE.search(line)
                if pm or gm:
                    if pm:
                        prompt_n.append(int(pm.group(1)))
                        prompt.append(float(pm.group(3)))
                    if gm:
                        gen_n.append(int(gm.group(1)))
                        gen.append(float(gm.group(3)))
                    lm = LOAD_RE.search(line)
                    if lm and pm:
                        startup.append(float(lm.group(1)) + float(pm.group(2)))
                    continue
                m = RATE_RE.search(line)
                if m:
                    low = line.lower()
                    if "prompt" in low:
                        prompt.append(float(m.group(1)))
                    elif "generat" in low or "decode" in low or "sample" in low:
                        gen.append(float(m.group(1)))
    out = [f"runs: {len(paths)}"]
    if prompt_n:
        out.append(f"prompt tokens: {prompt_n}")
    if gen_n:
        out.append(f"generated tokens: {gen_n}")
    for name, vals, unit in [
        ("prompt tok/s", prompt, ""),
        ("generation tok/s", gen, ""),
        ("startup to first token s (load+prefill)", startup, ""),
        ("peak RSS KiB", rss, ""),
        ("wall time s", wall, ""),
    ]:
        if not vals:
            out.append(f"{name}: MISSING (no parseable lines in logs)")
        elif len(vals) == 1:
            out.append(f"{name}: {vals[0]} (single run)")
        else:
            out.append(
                f"{name}: mean {statistics.mean(vals):.2f}, "
                f"range {min(vals):.2f}-{max(vals):.2f}, n={len(vals)}"
            )
    return "\n".join(out)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: summarize.py <log1> [log2 ...]", file=sys.stderr)
        sys.exit(64)
    print(summarize(sys.argv[1:]))
