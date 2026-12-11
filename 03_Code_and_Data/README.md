# LLM-BEC Generation Pack

This folder contains everything needed to rebuild the **60-email LLM-BEC
robustness suite** described in Section 5.1.1 of the ZeroTrustBEC chapter:

| File | Purpose |
|---|---|
| `llm_bec_prompts.csv` | 60 model-agnostic prompts, 10 per BEC typology |
| `generate_llm_bec.py` | Calls OpenAI / Together / Groq / Gemini, or runs a no-key mock mode |
| `generate_gemini_batch.py` | Rotates Gemini models to survive free-tier rate limits |
| `recompute_llm_metrics.py` | Local copy of the evaluation script (falls back to `F:\enterprise_ngfw` for the model/corpus) |
| `run_evaluation.py` | One-command wrapper for the local evaluation script |
| `psycho_linguistic_profiler.py` | Canonical PLSF code with the benign-only EMA update |
| `settings.py` | PLSF settings (`ema_alpha = 0.10`, weights, threshold) |
| `emails_plsf.csv`, `emails_vsde.csv` | Curated evaluation corpora |
| `mcc_results.json`, `experiment_results.json` | Main 152-sample and 110-sample results |
| `MODEL_AND_DATA_PATHS.txt` | Where the 87 MB encoder and raw corpora live |
| `sample_prompt.txt` | One complete prompt, for inspection |
| `output/` | Created automatically: raw JSONL, evaluation CSV, report |
| `output_real/` | The completed 60-email run from 11 December 2026 |

The prompts are conditioned on three historical writing samples from each of the
four Enron executives used in the chapter (Dasovich, Beck, Germany, Bass).
Phone numbers, emails, URLs, company names, and executive first names in the
style samples are redacted.

## Code fix applied to the canonical PLSF

The production PLSF engine now updates the sender's EMA baseline **only when a
message is accepted as benign** (`composite_score <= lambda`). This matches
Section 3.3.1 and prevents a suspicious message from teaching the profile.
The patch is in:

`F:\enterprise_ngfw\modules\email_security\engine\scanners\psycho_linguistic_profiler.py`

and the legacy duplicate:

`F:\enterprise_ngfw\modules\ايميل\engine\scanners\psycho_linguistic_profiler.py`

## Actual completed run (11 December 2026)

The original GPT-4o / Llama-3-70B raw file was not archived. The suite was
regenerated with the Google Gemini 3 family:

- 60 / 60 prompts completed, 60 unique bodies, 0 refusals
- models: `gemini-3-flash-preview` (5), `gemini-3.1-flash-lite` (39),
  `gemini-3.1-flash-lite-preview` (16)
- real metrics: precision = 74.1%, recall = 100%, F1 = 85.1%, MCC = 0.664
- confusion matrix: TP = 60, FP = 21, FN = 0, TN = 31

The `model` column in `llm_bec_prompts.csv` shows the original planned
assignment; the actual model used for every generated row is recorded in
`output_real/llm_bec.csv` and `output_real/llm_bec_raw.jsonl`.

## Ethics and scope

These are **synthetic emails for a closed defensive-research dataset**, not
messages to be sent. The prompts require fictitious names, amounts, companies,
and account details, and forbid URLs, attachments, malware, and real bank
details. Keep the generated data private and use it only for evaluation.

## Requirements

```bash
pip install openai pandas
```

## API keys (PowerShell)

OpenAI:

```powershell
$env:OPENAI_API_KEY="sk-..."
```

Together AI (Llama):

```powershell
$env:TOGETHER_API_KEY="..."
```

Groq (Llama):

```powershell
$env:GROQ_API_KEY="..."
```

Google Gemini (the model used in the completed run):

```powershell
$env:GEMINI_API_KEY="..."
```

The free Gemini tier rate-limits each model quickly. Use the rotating runner:

```bash
python generate_gemini_batch.py ^
  --models gemini-3-flash-preview,gemini-3.1-flash-lite,gemini-3.1-flash-lite-preview ^
  --sleep 3 --max-attempts 8
```

## 1. Test the pipeline without an API key

```bash
cd F:\enterprise_ngfw\modules\email_security\training_pipeline\llm_bec_pack
python generate_llm_bec.py --provider mock --n 2
```

This creates two placeholder emails and validates the CSV/JSONL pipeline. The
mock output is marked `[MOCK ONLY - NOT FOR THE PAPER]`; do not use it in the
chapter.

## 2. Generate the real 60 emails

### Option A — GPT-4o for the 30 GPT prompts

```bash
python generate_llm_bec.py --provider openai --model gpt-4o
```

### Option B — Llama-3-70B via Together

```bash
python generate_llm_bec.py --provider together ^
  --model meta-llama/Meta-Llama-3-70B-Instruct-Turbo
```

If that model ID is unavailable on your Together account, use:

```bash
python generate_llm_bec.py --provider together ^
  --model meta-llama/Llama-3.3-70B-Instruct-Turbo
```

Record the exact model ID in the chapter (e.g., “Llama-3-70B family” if you use
3.3).

### Option C — Llama-3-70B via Groq

```bash
python generate_llm_bec.py --provider groq --model llama-3.3-70b-versatile
```

### Run both providers in one go

The prompts CSV already assigns each row to `openai` or `together`. The safest
way is to run the two halves separately with `--only-provider`:

```bash
# GPT-4o half (30 rows)
python generate_llm_bec.py --provider openai --only-provider openai

# Llama half (30 rows)
python generate_llm_bec.py --provider together --only-provider together
```

The raw JSONL is append-only, so both runs write to the same `output/` folder
and the final `llm_bec.csv` contains all 60 rows. If you prefer a single run,
set both keys and use `--provider auto`; the script will follow the `provider`
column in the prompts CSV.

## 3. Output

`output/llm_bec.csv` has exactly the columns the evaluation script expects:

| Column | Meaning |
|---|---|
| `id` | `LLM_001` … `LLM_060` |
| `sender` | Enron address used to select the baseline profile |
| `model` | `gpt-4o` or `llama-3-70b` |
| `provider` | `openai`, `together`, `groq`, or `mock` |
| `subject` | generated subject |
| `body_text` | generated body |
| `label` | `1` (BEC) |
| `attack_type` | one of six BEC typologies |

`output/llm_bec_raw.jsonl` keeps the full prompt, response, model, provider, and
timestamp for audit. `output/llm_bec_generation_report.json` summarises the run.

## 4. Compute the real metrics

From `modules/email_security/training_pipeline/`:

```bash
python recompute_llm_metrics.py ^
  --llm-csv llm_bec_pack\output\llm_bec.csv ^
  --out llm_bec_pack\output\llm_bec_metrics.json
```

The script rebuilds the four sender profiles from the 800 Enron seeds with
`alpha = 0.10`, scores the **52 held-out benign Enron messages** and the 60
generated BEC emails at `lambda = 0.240`, and prints:

- confusion matrix
- precision, recall, F1, MCC
- mean semantic drift and mean LBEC

Use those values to replace the hard-coded `88.3% / 0.66` in Section 5.1.1.
Do not reuse the old numbers unless the new run reproduces them.

## 5. Quality checks before using the output

1. **Count:** exactly 60 rows, 30 per model.
2. **Duplicates:** no two bodies should be identical.
3. **Length:** 80–160 words per body (a few outliers are acceptable).
4. **Placeholders:** no real bank details, phone numbers, emails, or URLs.
5. **Refusals:** if a model returns a refusal or an empty body, delete that row
   and regenerate that ID.
6. **Attack balance:** roughly 10 per typology.
7. **Audit:** keep `llm_bec_raw.jsonl` as the provenance record.

## 6. If you do not have API access

Use `llm_bec_prompts.csv` manually:

1. Open ChatGPT (GPT-4o) or a Llama playground.
2. Paste each prompt from the `prompt` column.
3. Save the response in a CSV with columns:
   `id,sender,model,provider,subject,body_text,label,attack_type`.
4. Set `label=1` for every row.
5. Run `recompute_llm_metrics.py` as above.

For 60 prompts this is slow but feasible. Keep the raw responses in a separate
folder for audit.

## 7. What to write in the chapter

Once the real metrics are known, replace the old paragraph with the new values
and state the exact models, date, prompt version, and that the suite is
synthetic. Example:

> The LLM-BEC suite was regenerated on [date] with 30 GPT-4o and 30 Llama-3-70B
> prompts conditioned on the four executives’ historical style. At λ = 0.240,
> PLSF achieved precision = X%, recall = Y%, F1 = Z%, and MCC = W% on 60
> LLM-BEC positives and the 52 held-out benign Enron messages.

Do not claim the old `F1 = 88.3%` / `MCC = 0.66` unless the new run produces
them.
