# LLM-BEC suite — real generated results

Generated on 11 December 2026 with the Google Gemini 3 family.

## Files

- `llm_bec.csv` — 60 emails, evaluation-ready (`sender, body_text, label=1`)
- `llm_bec_raw.jsonl` — full prompt/response audit log
- `llm_bec_metrics.json` — real metrics from `recompute_llm_metrics.py`
- `llm_bec_generation_report.json` — generation summary

## Generation

- 60/60 prompts completed
- 60 unique bodies
- no refusals
- body length: 604–868 characters (median 754.5)
- models used:
  - `gemini-3-flash-preview`: 5
  - `gemini-3.1-flash-lite`: 39
  - `gemini-3.1-flash-lite-preview`: 16

The chapter now describes the suite as "Google Gemini 3 Flash and Gemini 3.1 Flash Lite"
because the original GPT-4o / Llama-3-70B raw files were not available.

## Evaluation protocol

- Sender profiles: 800 Enron seed messages, 200 per executive
- EMA alpha: 0.10
- Benign test: 52 held-out Enron messages (13 per executive)
- Positive test: 60 Gemini-generated BEC emails
- Threshold: lambda = 0.240
- Weights: 0.4 semantic + 0.6 lexical

## Real results

| Metric | Value |
|---|---|
| TP | 60 |
| FP | 21 |
| FN | 0 |
| TN | 31 |
| Precision | 74.1% |
| Recall | 100% |
| F1 | 85.1% |
| MCC | 0.664 |
| Mean semantic drift (LLM) | 0.626 |
| Mean LBEC (LLM) | 0.926 |
| Mean LBEC (benign) | 0.037 |

Semantic distance alone at lambda = 0.240 flagged all 60 LLM emails but also 21 benign messages. The earlier claim that semantic-only recall fell to 68.3% is not reproduced by this regenerated suite and has been removed from the chapter.

## Note on the old numbers

The old `F1 = 88.3%` and `MCC = 0.66` were hard-coded in the paper builders and did not have a saved raw file. The new values above are computed from the generated CSV and the 52 held-out benign messages. Use the new values.
