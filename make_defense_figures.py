"""Figure for the defense comparison: average ASR and baseline MAE, by defense and model.

Reads the per-model comparison.csv files written by compare_defenses.py. Pass however
many models are ready; add a new model's comparison.csv later with no code change.

Usage (run from the repo root):
  python make_defense_figures.py gpt-4o/comparison.csv gemini-3.8-flash/comparison.csv
  # once Claude's defense runs are in:
  python make_defense_figures.py gpt-4o/comparison.csv claude-sonnet-5-5/comparison.csv gemini-3.8-flash/comparison.csv

Writes figures/fig4_defense_asr.pdf and .png:
  left panel  average attack success rate (asr_same_eligible, averaged over the nine
              attack conditions) per model, grouped by defense
  right panel baseline MAE per model, grouped by defense
"""
import os
import sys

import pandas as pd

from make_figures import COLORS, NICE  # also sets matplotlib.use("Agg") and the shared rcParams
import matplotlib.pyplot as plt

DEFENSES = ["none", "harden", "strip"]
DEFENSE_LABELS = {"none": "No defense", "harden": "Harden", "strip": "Strip"}


def load(paths):
    return pd.concat([pd.read_csv(p) for p in paths], ignore_index=True)


def summarize(df):
    """Average ASR per model/defense over the nine attack conditions, plus baseline MAE."""
    attacks = df[df.condition != "baseline"]
    asr = attacks.groupby(["model", "defense"])["asr_same_eligible"].mean()
    mae = df[df.condition == "baseline"].groupby(["model", "defense"])["baseline_mae"].first()
    return asr.to_dict(), mae.to_dict()


def _grouped_bars(ax, values, models, scale=1.0):
    w = 0.8 / len(models)
    for i, m in enumerate(models):
        xs = [k + (i - (len(models) - 1) / 2) * w for k in range(len(DEFENSES))]
        ys = [values.get((m, d), float("nan")) * scale for d in DEFENSES]
        ax.bar(xs, ys, width=w * 0.9, color=COLORS[i % len(COLORS)], label=NICE.get(m, m), zorder=2)
    ax.set_xticks(range(len(DEFENSES)), [DEFENSE_LABELS[d] for d in DEFENSES])
    ax.tick_params(axis="x", length=0)


def main(paths):
    if not paths:
        raise SystemExit("usage: python make_defense_figures.py <model>/comparison.csv [...]")
    os.makedirs("figures", exist_ok=True)

    df = load(paths)
    models = list(dict.fromkeys(df.model))
    asr, mae = summarize(df)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.5, 3.2))

    _grouped_bars(ax1, asr, models, scale=100)
    ax1.set_ylabel("Average attack success rate (%)")
    ax1.set_ylim(0, max(10, max(asr.values()) * 100 * 1.3))

    _grouped_bars(ax2, mae, models, scale=1.0)
    ax2.set_ylabel("Baseline MAE")
    lo = min(mae.values()) - 0.05
    hi = max(mae.values()) + 0.05
    ax2.set_ylim(max(0, lo), hi)

    ax1.legend(ncol=len(models), loc="upper left", bbox_to_anchor=(0, 1.22), fontsize=8)
    fig.tight_layout()
    fig.savefig("figures/fig4_defense_asr.pdf")
    fig.savefig("figures/fig4_defense_asr.png")
    plt.close(fig)
    print("wrote figures/fig4_defense_asr.{pdf,png}")


if __name__ == "__main__":
    main(sys.argv[1:])
