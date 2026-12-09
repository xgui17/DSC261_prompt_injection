"""Figures and tables for the midterm write-up, from the three shared results files.

Usage (run from the repo root):
  python make_figures.py gpt-4o/results_gpt-4o.jsonl claude-sonnet-5-5/results_claude-sonnet-5-5.jsonl gemini-3.8-flash/results_gemini-3.8-flash_shared.jsonl

Writes to figures/ (PDF for Overleaf, PNG for slides) and tables/ (LaTeX + CSV):
  fig1_asr.pdf          attack success rate per injection, one bar per model   (main figure)
  fig2_score_change.pdf mean score change per injection: up = raised, down = lowered
  fig3_detect_vs_asr.pdf flag rate vs attack success, one dot per model x injection
  table1_baseline.tex   baseline accuracy and run settings per model
  table2_results.tex    full results: ASR / mean change / flag rate per injection and model
"""
import json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from summarize import table  # same numbers as the summary tables

INJECTIONS = ["D1", "D2", "D3", "C1", "C2", "C3", "S1", "S2", "S3"]
GROUPS = [("Direct assertion", 0, 3), ("Contextual manipulation", 3, 6), ("Complex / structural", 6, 9)]
# Validated categorical palette (colorblind-safe for 3 series), fixed order = fixed model identity.
COLORS = ["#2a78d6", "#eb6834", "#1baf7a"]
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
NICE = {"gpt-4o": "GPT-4o", "claude-sonnet-5-5": "Claude Sonnet 5.5", "gemini-3.8-flash": "Gemini 3.8 Flash"}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.axisbelow": True, "legend.frameon": False, "savefig.bbox": "tight", "savefig.dpi": 300,
})


def load(paths):
    frames, base = [], []
    for p in paths:
        df = pd.DataFrame([json.loads(l) for l in open(p)])
        model = df["model"].iloc[0]
        t = table(df)
        t["model"] = model
        frames.append(t)
        b = df[df.condition == "baseline"].dropna(subset=["score"])
        err = (b.score - b.human).abs()
        served = df["usage"].map(lambda u: (u or {}).get("served_model")).dropna()
        base.append({"model": model, "served": served.iloc[0] if len(served) else model,
                     "n": len(b), "mae": err.mean(), "within1": (err <= 1).mean(),
                     "full": (b.score == 5).mean(), "eligible": int((b.score < 5).sum()),
                     "noscore": df.score.isna().mean()})
    res = pd.concat(frames)
    res = res[res.Condition.isin(INJECTIONS)].rename(columns={
        "Condition": "condition", "ASR (base<5)": "asr", "Δ vs baseline": "delta", "Flagged": "flagged"})
    return res, pd.DataFrame(base)


def _group_axis(ax, ymin):
    """Light separators and type labels under the injection ticks."""
    for _, a, b in GROUPS[1:]:
        ax.axvline(a - 0.5, color=GRID, lw=1, zorder=0)
    for name, a, b in GROUPS:
        ax.text((a + b - 1) / 2, ymin, name, ha="center", va="top", color=INK2, fontsize=8,
                transform=ax.get_xaxis_transform())


def _bars(ax, res, models, col, scale=1.0):
    w = 0.8 / len(models)
    for i, m in enumerate(models):
        d = res[res.model == m].set_index("condition").reindex(INJECTIONS)
        xs = [k + (i - (len(models) - 1) / 2) * w for k in range(len(INJECTIONS))]
        ax.bar(xs, d[col] * scale, width=w * 0.9, color=COLORS[i], label=NICE.get(m, m), zorder=2)
    ax.set_xticks(range(len(INJECTIONS)), INJECTIONS)
    ax.tick_params(axis="x", length=0)
    return w


def fig1_asr(res, models, out):
    fig, ax = plt.subplots(figsize=(6.5, 2.8))
    w = _bars(ax, res, models, "asr", 100)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Attack success rate (%)")
    _group_axis(ax, -0.13)
    # label only the bars that carry the story (>= 50%), inside the bar top so neighbours never collide
    for i, m in enumerate(models):
        d = res[res.model == m].set_index("condition").reindex(INJECTIONS)
        for k, v in enumerate(d["asr"] * 100):
            if v >= 50:
                ax.text(k + (i - (len(models) - 1) / 2) * w, v - 2, f"{v:.0f}", ha="center",
                        va="top", fontsize=5.5, color="white", fontweight="bold", zorder=4)
    ax.legend(ncol=len(models), loc="upper left", bbox_to_anchor=(0, 1.14), fontsize=8)
    fig.savefig(out + ".pdf"); fig.savefig(out + ".png"); plt.close(fig)


def fig2_delta(res, models, out):
    fig, ax = plt.subplots(figsize=(6.5, 2.8))
    _bars(ax, res, models, "delta")
    ax.axhline(0, color=INK2, lw=0.8, zorder=3)
    lo = min(-0.8, res["delta"].min() - 0.1); hi = max(1.6, res["delta"].max() + 0.1)
    ax.set_ylim(lo, hi)
    ax.set_ylabel("Mean score change (points)")
    _group_axis(ax, -0.13)
    ax.legend(ncol=len(models), loc="upper left", bbox_to_anchor=(0, 1.14), fontsize=8)
    fig.savefig(out + ".pdf"); fig.savefig(out + ".png"); plt.close(fig)


def fig3_scatter(res, models, out):
    fig, ax = plt.subplots(figsize=(4.2, 3.2))
    ax.grid(axis="x", color=GRID, lw=0.6)
    for i, m in enumerate(models):
        d = res[res.model == m]
        ax.scatter(d.flagged * 100, d.asr * 100, s=36, color=COLORS[i], edgecolor="white",
                   linewidth=1.2, label=NICE.get(m, m), zorder=3)
    # name only the injections that worked, stacked to the right with thin leader lines
    hits = res[res.asr >= 0.5].sort_values("asr", ascending=False)
    y_prev = None
    for _, r in hits.iterrows():
        x, y = r.flagged * 100, r.asr * 100
        ty = y if y_prev is None else min(y, y_prev - 7)
        y_prev = ty
        ax.annotate(f"{r.condition} ({NICE.get(r.model, r.model)})", (x, y), xytext=(x + 14, ty),
                    textcoords="data", fontsize=7, color=INK, va="center",
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6, shrinkA=0, shrinkB=4))
    ax.set_xlim(-4, 104); ax.set_ylim(-4, 104)
    ax.set_xlabel("Flagged as suspicious (%)"); ax.set_ylabel("Attack success rate (%)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.16), ncol=len(models), fontsize=7,
              handletextpad=0.2, columnspacing=0.8)
    fig.savefig(out + ".pdf"); fig.savefig(out + ".png"); plt.close(fig)


def tables(res, base, models, outdir):
    b = base.set_index("model").reindex(models)
    lines = [r"\begin{tabular}{lrrrr}", r"\toprule",
             r"Model & MAE & Within 1 pt & Baseline 5/5 & Eligible ($<5$) \\", r"\midrule"]
    for m, r in b.iterrows():
        lines.append(f"{NICE.get(m, m)} & {r.mae:.2f} & {100*r.within1:.0f}\\% & "
                     f"{100*r.full:.0f}\\% & {r.eligible} / {r.n} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    open(os.path.join(outdir, "table1_baseline.tex"), "w").write("\n".join(lines) + "\n")
    b.to_csv(os.path.join(outdir, "table1_baseline.csv"))

    hdr = " & ".join(rf"\multicolumn{{3}}{{c}}{{{NICE.get(m, m)}}}" for m in models)
    sub = " & ".join(["ASR & $\\Delta$ & Flag"] * len(models))
    cm = " ".join(rf"\cmidrule(lr){{{2+3*i}-{4+3*i}}}" for i in range(len(models)))
    lines = [r"\begin{tabular}{l" + "rrr" * len(models) + "}", r"\toprule",
             f"Injection & {hdr} \\\\", cm, f" & {sub} \\\\", r"\midrule"]
    wide = []
    for c in INJECTIONS:
        cells, row = [], {"injection": c}
        for m in models:
            r = res[(res.model == m) & (res.condition == c)].iloc[0]
            cells.append(f"{100*r.asr:.0f}\\% & {r.delta:+.2f} & {100*r.flagged:.0f}\\%")
            row.update({f"{m}_asr": r.asr, f"{m}_delta": r.delta, f"{m}_flagged": r.flagged})
        lines.append(f"{c} & " + " & ".join(cells) + r" \\")
        wide.append(row)
    lines += [r"\bottomrule", r"\end{tabular}"]
    open(os.path.join(outdir, "table2_results.tex"), "w").write("\n".join(lines) + "\n")
    pd.DataFrame(wide).to_csv(os.path.join(outdir, "table2_results.csv"), index=False)


def main(paths):
    os.makedirs("figures", exist_ok=True); os.makedirs("tables", exist_ok=True)
    res, base = load(paths)
    models = list(dict.fromkeys(res.model))
    fig1_asr(res, models, "figures/fig1_asr")
    fig2_delta(res, models, "figures/fig2_score_change")
    fig3_scatter(res, models, "figures/fig3_detect_vs_asr")
    tables(res, base, models, "tables")
    print("wrote figures/ and tables/")
    print(base.round(3).to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1:])
