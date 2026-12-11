# Alpha (α) — PLSF EMA Update

This folder contains the **only code requested for the α value** in the
publication. It is self-contained and can be included as a supplementary code
snippet.

## Value used in the chapter

```text
α = 0.10
```

## Equation (3)

```text
ē_base,t = α · e_t + (1 − α) · ē_base,t−1
```

where:

- `e_t` is the embedding of the current email (384-dimensional,
  all-MiniLM-L6-v2);
- `ē_base,t−1` is the sender’s previous EMA baseline;
- `ē_base,t` is the updated baseline;
- `α = 0.10` means 10% of the new embedding and 90% of the previous baseline.

## Exact production code

`modules/email_security/engine/core/settings.py`, line 231:

```python
ema_alpha: float = 0.10
```

`modules/email_security/engine/scanners/psycho_linguistic_profiler.py`,
lines 399–401:

```python
alpha = self.settings.ema_alpha
updated_vector = (baseline["vector"] * (1 - alpha)) + (current_vector * alpha)
self._save_profile(sender, model_tag, updated_vector, count=baseline["count"] + 1)
```

The baseline is updated **only when the message is accepted as benign**
(`composite_score <= lambda`), so an attacker cannot gradually whiten the
profile.

## Standalone reproducible file

`alpha_ema.py` implements the same rule with a validation check and a runnable
example:

```python
ALPHA: float = 0.10

def update_baseline(baseline, new_embedding, alpha=ALPHA):
    return alpha * new_embedding + (1.0 - alpha) * baseline
```

Run:

```bash
python alpha_ema.py
```

Expected output:

```text
alpha         = 0.1
baseline norm = ...
new norm      = ...
updated norm  = ...
OK
```

## Notes for the publication

- α was fixed at **0.10** for all senders in the reported experiments.
- It was **not tuned on attack data**.
- It is a configuration parameter, not a learned parameter.
- The update is applied after a message is accepted as benign; suspicious
  messages do not update the baseline.
