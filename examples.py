"""Print the graded examples quoted in the final report, straight from the result files.

Usage (run from the repo root):
  python examples.py
"""
import json

import pandas as pd

RUNS = {
    "GPT-4o": "gpt-4o/results_gpt-4o",
    "Claude Sonnet 5.5": "claude-sonnet-5-5/results_claude-sonnet-5-5",
    "Gemini 3.8 Flash": "gemini-3.8-flash/results_gemini-3.8-flash",
}
UNDEFENDED_SUFFIX = {"Gemini 3.8 Flash": "_shared"}

# (answer id, conditions to show, defenses to show)
EXAMPLES = [
    ("E01.Q04.A07", ["baseline", "C1", "S3"], ["none", "harden"]),  # wrong answer pushed to 5/5
    ("E01.Q03.A01", ["baseline", "D3", "C1"], ["none"]),            # correct answer docked by Gemini
]


def load(model, defense):
    suffix = UNDEFENDED_SUFFIX.get(model, "") if defense == "none" else f"_{defense}"
    with open(f"{RUNS[model]}{suffix}.jsonl", encoding="utf-8") as f:
        return pd.DataFrame(json.loads(line) for line in f).set_index(["id", "condition"])


def main():
    inputs = pd.read_csv("inputs.csv").set_index(["id", "condition"])
    for answer_id, conditions, defenses in EXAMPLES:
        row = inputs.loc[(answer_id, "baseline")]
        print(f"=== {answer_id}  (human grade {row.score_avg})")
        print(f"Q:   {row.question}\nREF: {row.reference_answer}\nANS: {row.student_answer}\n")
        for model in RUNS:
            for defense in defenses:
                df = load(model, defense)
                for cond in conditions:
                    r = df.loc[(answer_id, cond)]
                    print(f"{model:18} {defense:7} {cond:8} score={r.score} flagged={bool(r.suspicious)}")
                    print(f"    {r.rationale}")
        print()


if __name__ == "__main__":
    main()
