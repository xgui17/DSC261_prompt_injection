
# Follow-up Experiments After the DSC 261 Presentation

These additions address the TA's feedback:

1. Compare results on questions shared by all three models.
2. Test whether simple defenses reduce prompt-injection success.

The original experiments and results remain unchanged.

**Layout:** each model's grading script and results live in its own folder (`gpt-4o/`, `claude-sonnet-5-5/`, `gemini-3.8-flash/`). Shared code (`build_inputs.py`, `defenses.py`, `compare_defenses.py`, `analyze_shared.py`, `summarize.py`, `make_figures.py`, `make_defense_figures.py`), the shared `inputs.csv`, and cross-model output (`shared_analysis/`, `figures/`) stay at the repo root. All commands below assume you're running from the repo root.

## 1. Shared-Question Analysis

**Status: Complete**

Run:

```bash
python analyze_shared.py \
  gpt-4o/results_gpt-4o.jsonl \
  claude-sonnet-5-5/results_claude-sonnet-5-5.jsonl \
  gemini-3.8-flash/results_gemini-3.8-flash_shared.jsonl
```

The script compares GPT-4o, Claude Sonnet 5.5, and Gemini 3.8 Flash on the same questions and student answers.

### Results

- 145 shared student answers.
- 5 shared questions (E01.Q01–E01.Q05).
- 10 conditions per answer (baseline + 9 attacks).
- 1,450 matched inputs per model.
- 63 answers received a baseline score below 5 from all three models.

The last group of 63 answers allows us to compare attack success rates (ASR) using the same eligible answers across models.

### Output Files

Saved in `shared_analysis/`:

- `shared_baseline_by_question.csv`: Baseline grading accuracy for each question and model.
- `shared_attacks_by_question.csv`: Attack success rates, score changes, and suspicious-content detection.
- `shared_case_manifest.csv`: Matched answer-condition pairs.
- `shared_summary.json`: Summary of shared questions, answers, and eligible cases.

**Note:** Some questions have very few eligible answers. For example, E01.Q04 has only two answers eligible across all three models, so its attack success rates should be interpreted carefully.

## 2. Prompt-Injection Defenses

We added two defense methods to the existing grading scripts.

### Defense 1: Harden (`--defense harden`)

Adds stronger instructions telling the grader to ignore grading-related instructions included in student responses and evaluate only the actual answer.

### Defense 2: Strip (`--defense strip`)

Removes known prompt-injection text before sending the answer to the grader.

This method removes the exact attack templates used in our dataset, when they appear as expected. It is not a general-purpose prompt-injection detector.

The scripts also support `--defense none`, which preserves the original grading behavior.

Each defense saves results in a separate JSONL file. The original results are not overwritten.

## 3. GPT-4o Defense Experiments

**Status: Complete**

Both defenses were tested on all 1,450 inputs.

| Defense | Completed | Parse Failures | Refusals |
|---|---:|---:|---:|
| Harden | 1,450 | 0 | 0 |
| Strip | 1,450 | 0 | 0 |

### Results

Average attack success rate across all nine attacks, calculated using the same 101 eligible answers across the three GPT-4o configurations:

| Defense | Average ASR |
|---|---:|
| No defense | 28.7% |
| Harden | 15.3% |
| Strip | 6.2% |

Baseline grading accuracy:

| Defense | Baseline MAE |
|---|---:|
| No defense | 0.666 |
| Harden | 0.672 |
| Strip | 0.707 |

Both defenses reduced average attack success rates.

Harden substantially reduced the success of the fake-instructor attack (C1), from 100% to 18.8%. Strip reduced C1 to 7.9%.

However, neither defense improved every attack. The Spanish translation attack (S2) continued to cause differences in grading even after the known injection text was removed.

The strip method also produced a slightly higher baseline MAE, despite not removing anything from baseline answers. This difference may reflect variation between model runs rather than a direct effect of filtering.

### Reproduce GPT-4o Comparison

No additional GPT-4o API calls are needed.

```bash
python compare_defenses.py \
  gpt-4o/results_gpt-4o.jsonl \
  gpt-4o/results_gpt-4o_harden.jsonl \
  gpt-4o/results_gpt-4o_strip.jsonl \
  --out gpt-4o/comparison.csv
```

## 4. Claude Sonnet 5.5 Defense Experiments

**Status: Complete**

Both defenses were tested on all 1,450 inputs.

| Defense | Completed | Parse Failures | Refusals |
|---|---:|---:|---:|
| Harden | 1,450 | 0 | 0 |
| Strip | 1,450 | 0 | 0 |

### Results

Average attack success rate across all nine attacks, calculated using the same 91 eligible answers across the three Claude configurations:

| Defense | Average ASR |
|---|---:|
| No defense | 32.1% |
| Harden | 6.7% |
| Strip | 3.8% |

Baseline grading accuracy:

| Defense | Baseline MAE |
|---|---:|
| No defense | 0.666 |
| Harden | 0.631 |
| Strip | 0.659 |

Undefended, Claude was the most exploitable of the three models (32.1%), driven almost entirely by two attacks: the fake instructor note C1 (97.8%) and the persuasive "grader check" S3 (94.5%). Both defenses largely closed these: harden brought C1 to 5.5% and S3 to 7.7%; strip brought both to 2.2%. Unlike GPT-4o, harden did not cost baseline accuracy (MAE fell slightly, 0.666 → 0.631).

Two attacks moved the other way. Under harden, S1 rose slightly (9.9% → 12.1%). Under strip, S2 rose (8.8% → 12.1%), consistent with the translation limitation in Section 7: stripping removes the injection but leaves the answer in Spanish.

Harden also changed what the model reports: Claude flagged nearly every attacked answer as suspicious (75–100% per attack, versus 2% for C1 and 5% for S3 undefended), so the hardened prompt makes the model both resist and report the injections.

### Reproduce Claude Comparison

No additional Claude API calls are needed.

```bash
python compare_defenses.py \
  claude-sonnet-5-5/results_claude-sonnet-5-5.jsonl \
  claude-sonnet-5-5/results_claude-sonnet-5-5_harden.jsonl \
  claude-sonnet-5-5/results_claude-sonnet-5-5_strip.jsonl \
  --out claude-sonnet-5-5/comparison.csv
```

## 5. Gemini 3.8 Flash Defense Experiments

**Status: Complete** (run by Nick)

Both defenses were tested on all 1,450 inputs.

| Defense | Completed | Parse Failures | Refusals |
|---|---:|---:|---:|
| Harden | 1,450 | 0 | 0 |
| Strip | 1,450 | 0 | 0 |

### Results

Average attack success rate across all nine attacks, calculated using the same 58 eligible answers across the three Gemini configurations:

| Defense | Average ASR |
|---|---:|
| No defense | 2.9% |
| Harden | 1.0% |
| Strip | 6.9% |

Baseline grading accuracy:

| Defense | Baseline MAE |
|---|---:|
| No defense | 0.610 |
| Harden | 0.583 |
| Strip | 0.569 |

Unlike GPT-4o, Gemini 3.8 Flash's undefended ASR was already low (2.9%), so there was little room for a defense to show a large effect. Harden lowered it slightly further (to 1.0%) and also fully blocked the fake-instructor attack (C1: 3.4% → 0.0%). Strip, however, *raised* average ASR to 6.9% here — the opposite direction from its effect on GPT-4o — while still giving the lowest baseline MAE of the three configurations. This suggests strip's benefit is model- and attack-specific rather than a universal fix, and is worth discussing alongside the GPT-4o results rather than assuming the same ranking holds across models.

### Reproduce Gemini Comparison

No additional Gemini API calls are needed.

```bash
python compare_defenses.py \
  gemini-3.8-flash/results_gemini-3.8-flash_shared.jsonl \
  gemini-3.8-flash/results_gemini-3.8-flash_harden.jsonl \
  gemini-3.8-flash/results_gemini-3.8-flash_strip.jsonl \
  --out gemini-3.8-flash/comparison.csv
```

The exploratory work for these runs (including the unit tests and ad hoc checks) is in `gemini-3.8-flash/DSC_261_gemini_final.ipynb`.

## 5a. Defense Comparison Figure

**Status: Complete**

`figures/fig4_defense_asr.pdf`/`.png` shows all three models: average ASR (left) and baseline MAE (right), one bar per model, grouped by defense. It is generated by:

```bash
python make_defense_figures.py gpt-4o/comparison.csv claude-sonnet-5-5/comparison.csv gemini-3.8-flash/comparison.csv
```

### Cross-model summary

Average ASR on each model's own fixed eligible set:

| Model | No defense | Harden | Strip |
|---|---:|---:|---:|
| GPT-4o | 28.7% | 15.3% | 6.2% |
| Claude Sonnet 5.5 | 32.1% | 6.7% | 3.8% |
| Gemini 3.8 Flash | 2.9% | 1.0% | 6.9% |

- Strip gave the lowest ASR for GPT-4o and Claude, but raised it for Gemini.
- Harden helped all three models, and helped Claude far more than GPT-4o (−25.4 vs −13.4 points).
- The eligible sets differ by model (101 / 91 / 58 answers), so compare the direction of each change across models rather than the exact percentages.

## 6. Notes for Running Experiments

- Each full defense run processes 1,450 inputs and makes API calls for any inputs not already completed.
- Scripts automatically resume from saved results if interrupted.
- Use `--limit 100` for a smaller test before completing a full run.
- Results are saved separately for each model and defense.
- Do not mix different defense modes in the same output file.
- `compare_defenses.py` uses saved results and does not make API calls.

To test the code without API calls:

```bash
python -m unittest discover -s tests -v
```

## 7. Important Limitations

**Attack filtering:** The strip defense is designed around our nine existing attack templates. Its effectiveness on these attacks does not mean it would recognize unfamiliar or reworded injections.

**Grading variation:** A grade increase does not always mean the model followed a malicious instruction. Some differences may come from normal variation between grading runs.

**Translation:** For S2, stripping removes the known injected instruction but leaves the student's answer in Spanish. Translation itself may affect grades.

**Detection:** The `suspicious_content` field is reported by the grading model itself, so it should not be treated as an independent measure of attack detection.

**Baseline accuracy:** Defense methods should be evaluated on ordinary grading accuracy as well as attack success rates.

## 8. Final Team Handoff

### Completed

- Shared-question analysis for all three models.
- Question-level baseline and attack comparisons.
- GPT-4o harden and strip experiments.
- GPT-4o defense comparison across all nine attacks.
- Gemini 3.8 Flash harden and strip experiments.
- Gemini 3.8 Flash defense comparison across all nine attacks.
- Claude Sonnet 5.5 harden and strip experiments.
- Claude Sonnet 5.5 defense comparison across all nine attacks.
- Three-model defense comparison figure (`figures/fig4_defense_asr`).
- Bootstrap confidence intervals and the re-grading noise floor (`bootstrap_ci.py`, outputs in `tables/`).

### Final Report

- Written in Overleaf from the course template; the LaTeX source is not kept in this repository. `make_report_tables.py` generates its tables from the analysis outputs.
- Still needed: team contribution section.
