"""Write the synthetic inputs of the toy figures into data/toy_*/ (data/ is git-ignored).

    uv run python -m origin.toy_data

Each toy's target.png is a render of the matching examples/*.opju; regenerate it with
`uv run python -m origin.inspect examples/example_<name>.opju <dir>` and copy <dir>/Graph*.png.
"""

import math
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data")


def _write(folder, name, rows):
    os.makedirs(os.path.join(DATA, folder), exist_ok=True)
    with open(os.path.join(DATA, folder, name), "w", newline="\n") as f:
        f.write("\n".join(rows) + "\n")


def main():
    random.seed(0)
    # grouped bar: 7 contexts x 3 methods
    rows = ["ctx\tmethod\tspeedup"]
    for i, c in enumerate(["2k", "4k", "8k", "16k", "32k", "64k", "128k"]):
        for m, base, slope in (("Sputnik", 0.68, 0.08), ("Coruscant", 1.21, -0.01), ("LooMM", 2.75, -0.27)):
            v = max(base + slope * i + random.uniform(-0.03, 0.03), 1.15 if i >= 5 else 0)
            rows.append(f"{c}\t{m}\t{v:.3f}")
    _write("toy_grouped_bar", "grouped_bar.tsv", rows)

    # grouped stacked: 2 phases x 3 models x 2 configs, 5 components summing to ~1
    rows = ["phase\tmodel\tconfig\tsparse\tdense\tattention\tothers\toverhead"]
    for phase in ("Inference", "Training"):
        for model in ("Q2.5-32B", "L3.1-70B", "Q2.5-72B"):
            for cfg in ("cuBLAS", "LooMM"):
                if phase == "Inference":
                    sp = 0.9 if cfg == "cuBLAS" else 0.77
                    parts = [sp, 0, 0.98 - sp - 0.02, 0.02, 0.0]
                else:
                    sp = 0.59 if cfg == "cuBLAS" else 0.35
                    parts = [sp, 0.0, 0.25 if cfg == "cuBLAS" else 0.4,
                             0.15 if cfg == "cuBLAS" else 0.22, 0.0 if cfg == "cuBLAS" else 0.03]
                parts = [p + random.uniform(-0.01, 0.01) if p else p for p in parts]
                rows.append("\t".join([phase, model, cfg] + [f"{p:.4f}" for p in parts]))
    _write("toy_grouped_stacked", "breakdown.tsv", rows)

    # timeline line: 50 pruning steps, two series
    rows = ["step\tno_cost_fn\tcost_fn"]
    for s in range(51):
        a = 1 + 0.95 / (1 + math.exp(-(s - 36) / 3)) + 0.004 * s
        b = 1.05 + 1.2 * (1 - math.exp(-s / 18)) + 0.02 * math.sin(s)
        rows.append(f"{s}\t{a:.4f}\t{b:.4f}")
    _write("toy_timeline_line", "timeline.tsv", rows)

    # correlation scatter: speedup vs coefficient of variation, two models
    rows = ["model\tcov\tspeedup"]
    for model, n, cmax, base, gain in (("Q2.5-70B", 560, 1.75, 2.6, 1.0), ("L3.1-70B", 280, 1.05, 1.9, 1.3)):
        for _ in range(n):
            c = random.uniform(0.05, cmax)
            rows.append(f"{model}\t{c:.4f}\t{base + gain * c * c + random.uniform(-0.08, 0.08):.4f}")
    _write("toy_scatter", "scatter.tsv", rows)

    # panels: 3 variants x utilization of 3 engines over time (us)
    # Levels and phase times read off examples/example_stacked_timeline_filled.png: overhead drops
    # to 0 between its two parts (~88-100 us), and every phase edge ramps over a few us.
    rows = ["t_us\tvariant\ttc\tcuda\toverhead"]
    ramp = 6  # us
    variants = (  # (engine, start, end, level, noise)
        ("Split", [("overhead", 0, 88, 56, 1.5), ("overhead", 100, 250, 77, 1.5),
                   ("cuda", 250, 545, 23, 1), ("tc", 545, 830, 89, 4)]),
        ("Coex", [("overhead", 0, 88, 56, 1.5), ("overhead", 100, 250, 76, 1.5),
                  ("tc", 250, 545, 88, 4), ("cuda", 250, 545, 24, 1)]),
        ("LooMM", [("tc", 0, 285, 89, 4), ("cuda", 0, 285, 39, 1.5)]),
    )
    for name, segments in variants:
        for t in range(0, 900, 4):
            u = {"tc": 0.0, "cuda": 0.0, "overhead": 0.0}
            for engine, a, b, level, noise in segments:
                if a <= t <= b:
                    edge = min(1.0, (t - a) / ramp if a else 1.0, (b - t) / ramp)
                    u[engine] = max(0.0, edge * (level + random.uniform(-noise, noise)))
            rows.append(f"{t}\t{name}\t{u['tc']:.2f}\t{u['cuda']:.2f}\t{u['overhead']:.2f}")
    _write("toy_panels", "utilization.tsv", rows)


if __name__ == "__main__":
    main()
