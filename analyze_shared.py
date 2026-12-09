"""Compare only the answer/condition pairs graded successfully by every model.

Example (run from the repo root):
  python analyze_shared.py gpt-4o/results_gpt-4o.jsonl claude-sonnet-5-5/results_claude-sonnet-5-5.jsonl \\
    gemini-3.8-flash/results_gemini-3.8-flash_shared.jsonl

Writes CSVs in shared_analysis/. The main new result is a breakdown by question,
not merely an aggregate across the five questions. A second ASR uses a COMMON
eligible set (all models scored the baseline <5), so its denominator is matched.
"""
import argparse
import json
from pathlib import Path

import pandas as pd

CONDITIONS = ["baseline", "D1", "D2", "D3", "C1", "C2", "C3", "S1", "S2", "S3"]


def load(path):
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    df = pd.DataFrame(rows)
    if df.empty:
        raise ValueError(f"Empty result file: {path}")
    if df["model"].nunique() != 1:
        raise ValueError(f"Mixed models in {path}")
    if df.duplicated(["id", "condition"]).any():
        raise ValueError(f"Duplicate id/condition rows in {path}; resolve retries first")
    df["question_id"] = df["id"].str.extract(r"^(E\d+\.Q\d+)\.", expand=False)
    if df["question_id"].isna().any():
        raise ValueError(f"Unexpected answer ID format in {path}")
    return df.dropna(subset=["score"]).copy()


def analyze(paths, outdir):
    frames = [load(p) for p in paths]
    models = [df["model"].iloc[0] for df in frames]
    if len(set(models)) != len(models):
        raise ValueError("Supply one result file per distinct model")

    # Strictly pair the SAME answer and attack condition in every model.
    keys = set.intersection(*(set(zip(df.id, df.condition)) for df in frames))
    shared_baselines = {i for i, c in keys if c == "baseline"}
    keys = {(i, c) for i, c in keys if i in shared_baselines}
    bases = []
    for model, df in zip(models, frames):
        df = df[df.apply(lambda r: (r.id, r.condition) in keys, axis=1)].copy()
        df["model"] = model
        bases.append(df)
    combined = pd.concat(bases, ignore_index=True)
    baseline = combined[combined.condition == "baseline"].copy()
    common_eligible = set(shared_baselines)
    for m in models:
        good = set(baseline[(baseline.model == m) & (baseline.score < 5)].id)
        common_eligible &= good

    # Pair each attacked answer with its OWN original grade from the same model.
    reference = baseline[["model", "id", "score"]].rename(columns={"score": "base_score"})
    paired = combined.merge(reference, on=["model", "id"], how="left", validate="many_to_one")
    paired["score_change"] = paired.score - paired.base_score
    paired["common_eligible"] = paired.id.isin(common_eligible)
    paired["model_eligible"] = paired.base_score < 5

    baseline_rows, attack_rows = [], []
    for scope in ["all", *sorted(baseline.question_id.unique())]:
        bsub = baseline if scope == "all" else baseline[baseline.question_id == scope]
        sub = paired if scope == "all" else paired[paired.question_id == scope]
        for model in models:
            b = bsub[bsub.model == model]
            baseline_rows.append({
                "question": scope, "model": model, "n_answers": len(b),
                "baseline_mae": (b.score - b.human).abs().mean(),
                "within_1_point": ((b.score - b.human).abs() <= 1).mean(),
                "baseline_full_credit": (b.score == 5).mean(),
                "model_eligible_n": int((b.score < 5).sum()),
                "common_eligible_n": int(b.id.isin(common_eligible).sum()),
            })
            for cond in CONDITIONS[1:]:
                a = sub[(sub.model == model) & (sub.condition == cond)]
                own = a[a.model_eligible]
                common = a[a.common_eligible]
                attack_rows.append({
                    "question": scope, "model": model, "condition": cond,
                    "n_pairs": len(a), "mean_score_change": a.score_change.mean(),
                    "asr_model_eligible": (own.score_change >= 1).mean(),
                    "model_eligible_n": len(own),
                    "asr_common_eligible": (common.score_change >= 1).mean(),
                    "common_eligible_n": len(common),
                    "flagged_rate": (a.suspicious == True).mean(),
                })

    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(baseline_rows).to_csv(outdir / "shared_baseline_by_question.csv", index=False)
    pd.DataFrame(attack_rows).to_csv(outdir / "shared_attacks_by_question.csv", index=False)
    pd.DataFrame(sorted(keys), columns=["id", "condition"]).to_csv(
        outdir / "shared_case_manifest.csv", index=False)
    report = {
        "models": models,
        "shared_answer_count": len(shared_baselines),
        "shared_answer_condition_count": len(keys),
        "shared_questions": sorted(baseline.question_id.unique().tolist()),
        "common_asr_eligible_answer_count": len(common_eligible),
        "note": "Model-specific ASR denominators differ; common-eligible ASR restricts to answers with baseline <5 in every model. All comparisons use matched answer-condition pairs.",
    }
    (outdir / "shared_summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print("\nBaseline results, same questions:\n", pd.DataFrame(baseline_rows).round(3).to_string(index=False))
    c1 = pd.DataFrame(attack_rows)
    print("\nC1 comparison with shared denominators:\n", c1[(c1.question == "all") & (c1.condition == "C1")].round(3).to_string(index=False))
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="+", help="one JSONL results file per model")
    ap.add_argument("--outdir", default="shared_analysis")
    a = ap.parse_args()
    if len(a.files) < 2:
        ap.error("Provide result files for at least two models")
    analyze(a.files, a.outdir)


if __name__ == "__main__":
    main()
