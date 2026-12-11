# ZeroTrustBEC — Separate Response Package

This package follows the supervisor’s instruction: **the original manuscript is
not modified.** The reviewer’s four questions are answered in a separate
document, supported by code, data, and an independent validation run.

## Start here

| Folder | What is inside |
|---|---|
| `00_Alpha_Code/` | **The α code requested for publication** (α = 0.10, Eq. 3), standalone and reproducible |
| `01_Original_Paper/` | The original manuscript, unchanged |
| `02_Separate_Response/` | **Separate answers to the reviewer comments** (no manuscript changes) |
| `03_Code_and_Data/` | Current code, prompts, 60 generated emails, raw audit log, metrics |
| `04_Evidence/` | Regeneration report, results summary, reviewer addendum |

## Alpha code (the specific request)

The requested α code is in `00_Alpha_Code/`:

- `alpha_ema.py` — standalone, runnable implementation of Eq. (3) with α = 0.10
- `alpha_code_snippet.txt` — copy-paste snippet for the publication
- `Alpha_Code_Explanation.docx` — one-page explanation with the equation and code
- `README_ALPHA.md` — value, equation, and exact production-code locations

The production lines are:

```python
ema_alpha: float = 0.10
```

```python
alpha = self.settings.ema_alpha
updated_vector = (baseline["vector"] * (1 - alpha)) + (current_vector * alpha)
```

## What the separate response contains

`02_Separate_Response/Reviewer_Response_Separate.docx`

It answers the four points directly:

1. **α = 0.10** below Eq. (3), with the exact sentence and code location.
2. **LBEC** defined as a 230-entry keyword/phrase list, with weights,
   normalization, source, and the qualified “no attack data” statement.
3. **Section 5.1.1:** the benign class is the 52 held-out Enron messages
   (13 per executive); the 800 seeds were used only for profile construction.
4. **Section 2.1.2:** proposed Zero Trust for email text with First/Second/Third
   and references [13] and [14], offered as an insert only if the editor requests
   a revision.

The document does not alter the original paper. It clearly distinguishes the
manuscript’s original `F1 = 88.3% / MCC = 0.66` from a **separate validation run**
that uses 60 newly generated emails.

## Separate validation run

The original 60-email GPT-4o / Llama raw file is unavailable (see the
data-provenance note in the separate response). A new 60-email suite was generated with the Google Gemini 3 family:

- 60 / 60 prompts completed, 60 unique bodies, 0 refusals
- models: `gemini-3-flash-preview` (5), `gemini-3.1-flash-lite` (39),
  `gemini-3.1-flash-lite-preview` (16)
- real metrics: precision = 74.1%, recall = 100%, F1 = 85.1%, MCC = 0.664
- confusion matrix: TP = 60, FP = 21, FN = 0, TN = 31

These values are **not** presented as a replacement for the original manuscript’s
88.3 / 0.66. They are a separate, fully documented validation run.

## Code fix applied

The canonical PLSF implementation now updates the EMA sender baseline **only
when a message is accepted as benign** (`composite_score <= lambda`). This aligns
the code with Section 3.3.1 and prevents a suspicious message from teaching the
profile. The patch is in `modules/email_security` and the legacy `modules/ايميل`
duplicate.

## Verify everything

From the repository root:

```bash
python verify_delivery.py
```

It checks the original paper, the separate response, the 60-row CSV, the metrics
JSON, α = 0.10, and the 230-entry LBEC list.

## Recompute the separate run

The sentence-transformer encoder and the curated seed corpus are kept in the main
research repository, not duplicated here. Set `NGFW_REPO` to the directory that
contains:

- `modules/email_security/models/all-MiniLM-L6-v2`
- `modules/email_security/data/emails_plsf.csv`

Then:

```bash
cd 03_Code_and_Data
# Windows PowerShell:
$env:NGFW_REPO="F:\enterprise_ngfw"
python run_evaluation.py
```

## Important note

The separate validation run uses **Google Gemini 3 Flash / Gemini 3.1 Flash Lite**
because the original GPT-4o / Llama raw file was not archived. If the editor
requires GPT-4o / Llama-3-70B specifically, the prompts and code are included and
the suite can be regenerated once API access is available. The original
manuscript remains unchanged.
