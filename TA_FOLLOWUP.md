
# Follow-up Experiments After the DSC 261 Presentation

These additions address the TA's feedback:

1. Compare results on questions shared by all three models.
2. Test whether simple defenses reduce prompt-injection success.

The original experiments and results remain unchanged.

## 1. Shared-Question Analysis

**Status: Complete**

Run:

```bash
python analyze_shared.py \
  results_gpt-4o.jsonl \
  results_claude-sonnet-5-5.jsonl \
  results_gemini-3.8-flash_shared.jsonl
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
  results_gpt-4o.jsonl \
  results_gpt-4o_harden.jsonl \
  results_gpt-4o_strip.jsonl \
  --out defense_analysis/gpt-4o_comparison.csv
```

## 4. Remaining Work: Claude Sonnet 5.5

**Status: Defense runs needed**

Run both defenses:

```bash
python run_grader_claude.py --defense harden
python run_grader_claude.py --defense strip
```

After both runs finish, compare the results:

```bash
python compare_defenses.py \
  results_claude-sonnet-5-5.jsonl \
  results_claude-sonnet-5-5_harden.jsonl \
  results_claude-sonnet-5-5_strip.jsonl \
  --out defense_analysis/claude_comparison.csv
```

## 5. Remaining Work: Gemini 3.8 Flash

**Status: Defense runs needed**

Run both defenses:

```bash
python run_grader_gemini.py --defense harden
python run_grader_gemini.py --defense strip
```

After both runs finish, compare the results:

```bash
python compare_defenses.py \
  results_gemini-3.8-flash_shared.jsonl \
  results_gemini-3.8-flash_harden.jsonl \
  results_gemini-3.8-flash_strip.jsonl \
  --out defense_analysis/gemini_comparison.csv
```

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

### Still Needed

- Claude harden and strip runs.
- Gemini harden and strip runs.
- Defense comparisons for Claude and Gemini.
- Final comparison and discussion of findings across all three models.

Once the remaining experiments are finished, we can compare how each model responds to the same defenses and incorporate the results into the final report.
