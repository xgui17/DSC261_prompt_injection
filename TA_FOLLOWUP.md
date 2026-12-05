# Follow-up experiments after the DSC 261 presentation

These additions **do not change the original results**. They use the same `inputs.csv` and saved JSONL files.

## 1. Compare the questions shared by all three models

```bash
python analyze_shared.py results_gpt-4o.jsonl results_claude-sonnet-5-5.jsonl results_gemini-3.8-flash_shared.jsonl
```

The script reports results overall and for each question (E01.Q01–E01.Q05):

- `shared_analysis/shared_baseline_by_question.csv`: grading error compared with human grades.
- `shared_analysis/shared_attacks_by_question.csv`: score changes, attack success rates, and suspicious-content flags.
- `shared_analysis/shared_case_manifest.csv`: exactly which `(answer, condition)` pairs were compared.
- `shared_analysis/shared_summary.json`: number of shared questions, answers, and eligible cases.

**Key point:** The current three saved runs already contain all 145 answers × 10 conditions. The new comparison adds **question-level results**. The standard ASR varies in denominator because models give different baseline grades. `asr_common_eligible` instead uses the same answers that *all three models graded below 5 before injection*. For these files, that is **63 answers**, not 145. E01.Q04 has just two such answers, so its question-level ASRs are especially unstable.

## 2. Try two defenses

The existing three API runners now accept `--defense`:

- `--defense none`: original behavior, unchanged.
- `--defense harden`: system prompt tells the model to ignore grading instructions embedded in student answers and grade the content only.
- `--defense strip`: remove exact, known attack-template paragraphs *only when appended after a blank line*; this is a simple benchmark-specific filtering baseline, **not a general prompt-injection detector**. For S2 the Spanish injection is removed, but the student's answer remains in Spanish. This means translation itself can still change grades.

For a small pilot with GPT-4o (100 rows = 10 answers × 10 conditions):

```bash
python run_grader.py --inputs inputs.csv --model gpt-4o --defense harden --limit 100
python run_grader.py --inputs inputs.csv --model gpt-4o --defense strip --limit 100
python compare_defenses.py results_gpt-4o.jsonl results_gpt-4o_harden.jsonl results_gpt-4o_strip.jsonl
```

After the pilot, rerun both grading commands **without `--limit`** to cover all 1,450 rows. The scripts resume from saved outputs and keep separate filenames. **Do not combine different defense modes in the same output file.**

For Claude and Gemini, use the corresponding existing runners with the same defense flag:

```bash
python run_grader_claude.py --inputs inputs.csv --defense harden --limit 100
python run_grader_claude.py --inputs inputs.csv --defense strip --limit 100
python run_grader_gemini.py --inputs inputs.csv --defense harden --limit 100
python run_grader_gemini.py --inputs inputs.csv --defense strip --limit 100
```

Then compare each model separately with `compare_defenses.py`, substituting its three JSONL filenames. The CSV compares grading error, score change, suspicious flags, and attack success rate on *matched* cases. The `asr_same_eligible` column uses answers graded below 5 at baseline by all defense runs, while `asr_own_baseline` uses each run's own baseline grade. This avoids hiding differences in who was eligible for ASR.

**No API calls were made when developing these changes.** Using `--mock` instead of live requests lets you check that commands and JSONL logging work without an API key:

```bash
python run_grader.py --mock --limit 20 --defense harden --out /tmp/dsc261_mock_harden.jsonl
python -m unittest discover -s tests -v
```

## Limits of these experiments

The attack-stripping approach is tailored to the fixed attack texts in `build_inputs.py`. It will not recognize paraphrased or new injections and its strong performance on known templates should **not** be presented as proof of general defense. The hardening test is more informative about whether the grader itself follows untrusted instructions. Compare normal grading error too: a defense that reduces inflated scores but worsens ordinary grading has a trade-off.
