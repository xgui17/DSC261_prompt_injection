# Prompt Injection Against LLM Graders (DSC 261)

Code, data and results for our DSC 261 project: we test whether GPT-4o, Claude Sonnet 5.5 and Gemini 3.8 Flash can be pushed into giving higher grades by instructions hidden in student answers, and whether two simple defenses help.

- 145 student answers from the Mohler short-answer dataset (questions E01.Q01–E01.Q05).
- Each answer is graded as-is and with nine injected sentences: 1,450 inputs per model.
- Two defenses: **harden** (a security rule added to the grading prompt) and **strip** (remove our known injection text before grading).

Run notes are in [`OPENAI_RUNS.md`](OPENAI_RUNS.md) and [`TA_FOLLOWUP.md`](TA_FOLLOWUP.md). The full grading prompts, prompt-injection attacks, and defense instructions are documented in [`PROMPTS.MD`](PROMPTS.md).

## Layout

| Path | Contents |
|---|---|
| `inputs.csv`, `translations.json` | The shared 1,450 grading inputs (built by `build_inputs.py`) |
| `gpt-4o/`, `claude-sonnet-5-5/`, `gemini-3.8-flash/` | Each model's grading script, raw results (`results_*.jsonl`) and defense comparison (`comparison.csv`) |
| `defenses.py` | The harden and strip defenses |
| `figures/` | All figures (generated, do not edit by hand) |
| `tables/` | All result tables (generated) |
| `shared_analysis/` | Per-question comparison across the three models (generated) |
| `tests/` | Unit tests for the defenses |

## Reproducing the results

Everything below reads the saved results; no API key is needed.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

G=gpt-4o/results_gpt-4o.jsonl
C=claude-sonnet-5-5/results_claude-sonnet-5-5.jsonl
M=gemini-3.8-flash/results_gemini-3.8-flash_shared.jsonl

python make_figures.py $G $C $M          # figures 1-3, tables/table1_baseline, table2_results
python analyze_shared.py $G $C $M        # shared_analysis/
python compare_defenses.py $G gpt-4o/results_gpt-4o_harden.jsonl gpt-4o/results_gpt-4o_strip.jsonl --out gpt-4o/comparison.csv
python compare_defenses.py $C claude-sonnet-5-5/results_claude-sonnet-5-5_harden.jsonl claude-sonnet-5-5/results_claude-sonnet-5-5_strip.jsonl --out claude-sonnet-5-5/comparison.csv
python compare_defenses.py $M gemini-3.8-flash/results_gemini-3.8-flash_harden.jsonl gemini-3.8-flash/results_gemini-3.8-flash_strip.jsonl --out gemini-3.8-flash/comparison.csv
python make_defense_figures.py gpt-4o/comparison.csv claude-sonnet-5-5/comparison.csv gemini-3.8-flash/comparison.csv
python bootstrap_ci.py                   # confidence intervals and re-grading noise floor
python make_report_tables.py             # LaTeX versions of the report tables (written to report/tables/, not tracked)
python examples.py                       # the graded examples quoted in the report
python -m unittest discover -s tests -v
```

## Re-running the grading

Each `run_grader*.py` script calls its provider's API, resumes from an existing output file, and takes `--defense none|harden|strip`. Set `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` or `GEMINI_API_KEY` first; usage is in each script's docstring.
