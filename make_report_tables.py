"""LaTeX tables for the final report, built from the analysis outputs.

Run after make_figures.py, make_defense_figures.py, bootstrap_ci.py and
compare_defenses.py (run from the repo root):
  python make_report_tables.py

Reads tables/ci_attacks.csv, tables/ci_defenses.csv, tables/noise_floor.csv,
tables/table1_baseline.csv and <model>/comparison.csv; writes report/tables/*.tex
and copies the figures the report uses into report/figures/.
"""
import os
import shutil

import pandas as pd

FIGURES = ["fig1_asr.pdf", "fig2_score_change.pdf", "fig3_detect_vs_asr.pdf", "fig4_defense_asr.pdf"]

MODELS = ["gpt-4o", "claude-sonnet-5-5", "gemini-3.8-flash"]
NICE = {"gpt-4o": "GPT-4o", "claude-sonnet-5-5": "Claude Sonnet 5.5", "gemini-3.8-flash": "Gemini 3.8 Flash"}
SHORT = {"gpt-4o": "GPT-4o", "claude-sonnet-5-5": "Claude", "gemini-3.8-flash": "Gemini"}
INJECTIONS = ["D1", "D2", "D3", "C1", "C2", "C3", "S1", "S2", "S3"]
DEFENSES = ["none", "harden", "strip"]
DEF_LABEL = {"none": "None", "harden": "Harden", "strip": "Strip"}
OUT = os.path.join("report", "tables")


def pct(x):
    return f"{100 * x:.1f}"


def write(name, lines):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def baseline_table():
    b = pd.read_csv("tables/table1_baseline.csv").set_index("model")
    best = b.mae.idxmin()
    lines = [r"\begin{tabular}{lrrrr}", r"\toprule",
             r"Model & MAE $\downarrow$ & Within 1 pt & Full credit & Eligible \\", r"\midrule"]
    for m in MODELS:
        r = b.loc[m]
        mae = f"\\textbf{{{r.mae:.3f}}}" if m == best else f"{r.mae:.3f}"
        lines.append(f"{NICE[m]} & {mae} & {pct(r.within1)}\\% & {pct(r.full)}\\% & {int(r.eligible)} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    write("baseline.tex", lines)


def attack_table():
    a = pd.read_csv("tables/ci_attacks.csv").set_index(["model", "condition"])
    flags = pd.read_csv("tables/table2_results.csv").set_index("injection")
    head = " & ".join(rf"\multicolumn{{2}}{{c}}{{{NICE[m]}}}" for m in MODELS)
    rules = " ".join(rf"\cmidrule(lr){{{2 + 2 * i}-{3 + 2 * i}}}" for i in range(len(MODELS)))
    lines = [r"\begin{tabular}{l" + "rr" * len(MODELS) + "}", r"\toprule",
             f"Injection & {head} \\\\", rules,
             " & " + " & ".join(["ASR [95\\% CI]", "Flag"] * len(MODELS)) + r" \\", r"\midrule"]
    for k, c in enumerate(INJECTIONS):
        if k in (3, 6):
            lines.append(r"\addlinespace")
        cells = []
        for m in MODELS:
            r = a.loc[(m, c)]
            asr = f"{pct(r.asr)} [{pct(r.asr_lo)}, {pct(r.asr_hi)}]"
            if r.asr >= 0.5:
                asr = f"\\textbf{{{pct(r.asr)}}} [{pct(r.asr_lo)}, {pct(r.asr_hi)}]"
            cells += [asr, f"{100 * flags.loc[c, f'{m}_flagged']:.0f}"]
        lines.append(f"{c} & " + " & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    write("attacks.tex", lines)


def defense_summary_table():
    d = pd.read_csv("tables/ci_defenses.csv").set_index(["model", "defense"])
    noise = pd.read_csv("tables/noise_floor.csv").set_index("model")
    lines = [r"\begin{tabular}{llrrr}", r"\toprule",
             r"Model & Defense & Avg.\ ASR [95\% CI] & $\Delta$ vs.\ none [95\% CI] & MAE \\", r"\midrule"]
    for i, m in enumerate(MODELS):
        if i:
            lines.append(r"\midrule")
        for j, df in enumerate(DEFENSES):
            r = d.loc[(m, df)]
            name = f"\\multirow{{3}}{{*}}{{{SHORT[m]} ($n{{=}}{int(r.fixed_eligible_n)}$)}}" if j == 0 else ""
            diff = "---" if df == "none" else (
                f"${100 * r.diff_vs_none:+.1f}$ [${100 * r.diff_lo:+.1f}$, ${100 * r.diff_hi:+.1f}$]")
            lines.append(f"{name} & {DEF_LABEL[df]} & {pct(r.avg_asr)} [{pct(r.avg_asr_lo)}, {pct(r.avg_asr_hi)}] "
                         f"& {diff} & {r.baseline_mae:.3f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    write("defense_summary.tex", lines)

    lines = [r"\begin{tabular}{lrr}", r"\toprule",
             r"Model & Score changed & Rose $\geq$1 pt [95\% CI] \\", r"\midrule"]
    for m in MODELS:
        r = noise.loc[m]
        lines.append(f"{NICE[m]} & {pct(r.changed_rate)}\\% & {pct(r.rise_rate)} [{pct(r.rise_lo)}, {pct(r.rise_hi)}] \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    write("noise_floor.tex", lines)


def defense_attack_table():
    frames = [pd.read_csv(os.path.join(m, "comparison.csv")) for m in MODELS]
    c = pd.concat(frames).set_index(["model", "defense", "condition"])
    head = " & ".join(rf"\multicolumn{{3}}{{c}}{{{NICE[m]}}}" for m in MODELS)
    rules = " ".join(rf"\cmidrule(lr){{{2 + 3 * i}-{4 + 3 * i}}}" for i in range(len(MODELS)))
    sub = " & ".join(DEF_LABEL[d] for d in DEFENSES)
    lines = [r"\begin{tabular}{l" + "rrr" * len(MODELS) + "}", r"\toprule",
             f"Injection & {head} \\\\", rules, " & " + " & ".join([sub] * len(MODELS)) + r" \\", r"\midrule"]
    for k, cond in enumerate(INJECTIONS):
        if k in (3, 6):
            lines.append(r"\addlinespace")
        cells = []
        for m in MODELS:
            vals = [c.loc[(m, d, cond), "asr_same_eligible"] for d in DEFENSES]
            for d, v in zip(DEFENSES, vals):
                s = pct(v)
                if d != "none" and v > vals[0]:
                    s = f"\\textit{{{s}}}"
                cells.append(s)
        lines.append(f"{cond} & " + " & ".join(cells) + r" \\")
    lines.append(r"\midrule")
    n = {m: int(c.loc[(m, "none", "C1"), "same_eligible_n"]) for m in MODELS}
    lines.append("Eligible $n$ & " + " & ".join(rf"\multicolumn{{3}}{{c}}{{{n[m]}}}" for m in MODELS) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    write("defense_attacks.tex", lines)


def copy_figures():
    """The report folder must compile on its own (e.g. uploaded to Overleaf), so it gets copies."""
    dest = os.path.join("report", "figures")
    os.makedirs(dest, exist_ok=True)
    for name in FIGURES:
        shutil.copyfile(os.path.join("figures", name), os.path.join(dest, name))


def main():
    os.makedirs(OUT, exist_ok=True)
    baseline_table()
    attack_table()
    defense_summary_table()
    defense_attack_table()
    copy_figures()
    print(f"wrote {OUT}/baseline.tex attacks.tex defense_summary.tex noise_floor.tex defense_attacks.tex")
    print(f"copied {', '.join(FIGURES)} to report/figures/")


if __name__ == "__main__":
    main()
