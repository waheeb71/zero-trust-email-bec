# Responses to Reviewer Comments — Supporting Document

**No changes are made to the original manuscript.** This document is a separate
response package: it gives the exact answers, code, data, and a separate
validation run that the editor or reviewer can inspect without altering the
submitted paper.

Date: 11 December 2026

---

## Scope

The reviewer raised four points:

1. the numerical value of α below Eq. (3);
2. the definition, size, normalization, and source of LBEC, including the
   “no attack data” qualification;
3. the benign dataset behind the Section 5.1.1 values F1 = 88.3% and MCC = 0.66;
4. the rewrite of Section 2.1.2 as a Zero Trust for email discussion.

For each point this document provides (i) a direct answer, (ii) exact text that
can be inserted **if** the editor requests a revision, and (iii) the code or data
provenance. The original manuscript is not modified.

---

## Comment 1 — Numerical value of α

**Answer:** α = 0.10.

**Suggested text below Eq. (3):**

> where α ∈ (0, 1] is the smoothing coefficient. In the present study α = 0.10
> for all senders, so each accepted message contributes 10% of its embedding to
> the updated baseline while 90% is retained from the previous baseline. This
> value was fixed in the PLSF configuration and was not tuned on attack data.
> Gradual, legitimate changes in a sender’s topics and tone are absorbed into the
> baseline, whereas an abrupt departure, such as an out-of-character payment
> demand, produces a large drift. The EMA also keeps the stored profile compact:
> one vector per sender is kept rather than the full email history.

**Code provenance:**

`modules/email_security/engine/core/settings.py`, line 231:

```python
ema_alpha: float = 0.10
```

---

## Comment 2 — Definition of LBEC

**Direct answers:**

| Item | Answer |
|---|---|
| Type | Manually curated list of exact keyword/phrase indicators. Not a regex set and not a trained model. |
| Number of indicators | **230** phrase entries: 194 English + 36 Arabic. |
| Weights | Fixed severity values: **0.35, 0.45, 0.55**. |
| Normalization | `LBEC(x) = min(1, Σ w_i · 1[p_i occurs in x])`. Each phrase is counted at most once; the score is not length-normalized and is not a probability. |
| Source | Documented BEC fraud categories plus inspection of BEC messages, including Nazario/Nigerian Fraud and the LLM-generated mimicry suite used in the study. The list was expanded iteratively after false negatives on mimicry messages. |
| “No attack data was used” | **Qualified.** No attack email was used to fit the sentence encoder, construct the sender baseline, or calibrate λ. Attack samples did inform the LBEC vocabulary. The composite LLM result is therefore an attack-informed upper bound, not a strictly zero-shot estimate. |

**Suggested text before Eq. (2):**

> Semantic drift alone is insufficient against AI-generated BEC, because an LLM
> can mimic the surface style of an executive and keep the drift small. PLSF
> therefore adds a lexical risk scanner, LBEC ∈ [0, 1], that detects fraud cues
> typical of BEC, namely urgent payment requests, invoice or banking-detail
> manipulation, and authority pressure.
>
> LBEC is not a trained classifier and not a set of regular expressions; it is a
> manually curated list of 230 BEC keyword and phrase indicators. Each indicator
> p_i carries a fixed severity weight w_i ∈ {0.35, 0.45, 0.55}. The score is the
> sum of the weights of all indicators that occur as case-insensitive substrings
> in the normalised body, with each indicator counted at most once and the total
> clipped to unity: LBEC(x) = min{1, Σ_{i=1}^{230} w_i · 1[p_i occurs in x]},
> where 1[·] is the indicator function. The result is an accumulated evidence
> score rather than a probability, and it is deliberately not normalised by
> message length or by the number of indicators. The English entries cover wire
> and financial fraud (26), gift-card fraud (14), cryptocurrency and wallet fraud
> (20), invoice and vendor fraud (22), payroll diversion (35), authority
> impersonation (32), urgency and time pressure (14), and secrecy or social
> engineering (31); a further 36 Arabic-language entries support local
> deployment.
>
> The inventory is attack-informed. It was assembled by the authors from
> documented BEC fraud categories and common social-engineering cues [11, 12]
> and from inspection of BEC messages, including samples from the
> Nazario/Nigerian Fraud corpora and the LLM-generated impersonation suite used
> in this study; it was expanded iteratively when false negatives on mimicry
> messages revealed missing cues. The per-phrase weights are fixed severity
> values assigned by the authors rather than fitted by an optimizer, but the
> phrase list itself was shaped by attack samples. Accordingly, the statement
> that “no attack data was used” is qualified: no attack email was used to fit
> the sentence encoder, construct the sender baseline, or calibrate λ, but attack
> samples did inform the LBEC vocabulary. The composite LLM-robustness result is
> therefore an attack-informed upper bound rather than a strictly zero-shot
> estimate; the semantic-only baseline is reported separately in Section 5.1.1.
> No test-set optimisation of the encoder or threshold was performed.

**Suggested sentence after Eq. (2):**

> No labelled attack samples are used to construct the sender baseline or
> calibrate the sender-specific operating threshold; in this sense, sender-profile
> calibration is benign-only. This claim does not extend to the LBEC lexicon,
> which is attack-informed as described above: attack samples informed the
> design-time phrase inventory, but not the sentence encoder, the sender baseline,
> or λ.

**Code provenance:**

`modules/email_security/engine/scanners/psycho_linguistic_profiler.py`,
lines 149–290. The scoring function is:

```python
def _compute_lexical_bec_score(self, text: str) -> float:
    text_lower = text.lower()
    risk = 0.0
    for phrase, weight in self.BEC_INDICATORS.items():
        if phrase in text_lower:       # exact case-insensitive substring
            risk += weight             # each phrase counted once
    return min(risk, 1.0)              # clipped, not length-normalised
```

---

## Comment 3 — Benign dataset behind F1 = 88.3% and MCC = 0.66

**Direct answer:** Under the manuscript’s protocol, the benign class is the
**52 held-out benign Enron messages** in the primary test pool (13 per executive:
Dasovich, Beck, Germany, Bass). The **800 seed messages** were used only to build
the sender profiles and were not part of the test. The positive class is the
**60 LLM-generated BEC emails**.

**Important provenance note:** the exact raw file that produced the original
`F1 = 88.3%` and `MCC = 0.66` is no longer available. The old code snapshot and
that file were stored on a colleague’s laptop that was stolen. Because the
laboratory policy prohibited uploading code or email data to cloud services,
there was no cloud backup. The reported quartet is also not internally
consistent with a 60-positive / 52-negative matrix: with TP = 55, FN = 5,
FP = 10, TN = 42, the MCC is 0.732, not 0.66. This is one reason the original raw
file is needed.

**Separate validation run (not a correction to the manuscript):** to avoid
leaving the question unanswered, a new 60-email suite was generated with the
Google Gemini 3 family and evaluated with the same 52 held-out benign messages,
α = 0.10, and λ = 0.240. The run is independent and is reported separately.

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

At λ = 0.240, semantic distance alone flagged all 60 LLM emails but also 21
benign messages; the composite model’s advantage in this suite is precision, not
recall. This separate run does **not** reproduce the original 88.3 / 0.66 and is
not presented as a replacement for the manuscript’s numbers. It demonstrates
that the current pipeline is reproducible and provides a full confusion matrix.

If the editor or reviewer requires the original GPT-4o / Llama-3-70B suite
specifically, the suite can be regenerated once API access is available; the
prompts and code are included in the repository.

**Files for this separate run:**

- `03_Code_and_Data/output_real/llm_bec.csv` — 60 generated emails
- `03_Code_and_Data/output_real/llm_bec_raw.jsonl` — full prompt/response audit log
- `03_Code_and_Data/output_real/llm_bec_metrics.json` — confusion matrix and metrics
- `03_Code_and_Data/output_real/llm_bec_generation_report.json` — generation summary

---

## Comment 4 — Proposed rewrite of Section 2.1.2

The following text is offered as a **suggested insert** if the editor requests a
revision. It is not applied to the original manuscript.

> Zero Trust (ZT) replaces perimeter-based trust with explicit, per-request
> verification [9, 10]. In email, the request is not a network flow but the
> delivery of a message that asks the recipient to believe a sender and act on
> the content. The protected asset is therefore the recipient’s inbox and
> decision process, not only the mail server or the SMTP path. This distinction
> matters because the conventional email trust chain authenticates the sending
> domain and transport, whereas BEC exploits the gap between a technically
> authentic message and a trustworthy request. A Zero Trust email architecture
> treats every message as untrusted until independent evidence supports delivery,
> and it enforces the result at a policy enforcement point in the mail path
> rather than at the network edge.
>
> First, identity and protocol authentication are necessary but not sufficient.
> SPF, DKIM, and DMARC establish that a domain authorised a message and that its
> content was not altered in transit; they do not establish that the author
> intended the request or that the account was not compromised. A compromised
> internal mailbox can satisfy every protocol check, so the policy decision must
> also test sender behavioural consistency, the semantics of the request, and the
> integrity of what the recipient will actually see. Second, the decision and
> enforcement functions should be separated. A policy decision point (PDP) fuses
> independent evidence—sender-profile drift, lexical BEC cues, and
> DOM-to-rendered-text divergence—into a per-message risk, while a policy
> enforcement point (PEP) in the NGFW or mail gateway applies least-privilege
> outcomes: allow, quarantine, strip active content, or invoke a sandboxed visual
> render. This separation is the email analogue of the PDP/PEP split in ZTA and
> limits the damage that a single compromised or spoofed signal can cause. Third,
> trust must be continuously re-evaluated and the system must assume breach.
> Sender baselines adapt through exponential smoothing, thresholds are
> recalibrated on benign history, and no single parser, protocol check, or
> previous allow decision is treated as permanent. Per-sender profiles also
> provide a form of micro-segmentation: a message that is normal for one executive
> is not normal for another.
>
> The economics and the limits of ZT apply to email as well. Adahman et al. [13]
> show that ZTA can be cost-effective when tools are selected according to
> organisational size and risk and when the benefit is expressed through reduced
> annual loss expectancy; this supports a staged email deployment in which the
> expensive rendering path runs only for suspicious messages. Fernandez and
> Brazhuk [14] caution, however, that ZT is an architectural approach rather than
> a product, that proposed ZTAs can add redundant checks and policy complexity,
> and that implementations must be evaluated against classical security
> principles. For email, labelling a gateway “zero trust” is therefore not
> evidence of security. The claim is meaningful only when the policy is explicit,
> the evidence sources are independent, the enforcement point lies in the delivery
> path, and the false-positive and operational costs are measured. The framework
> in this chapter is designed as one such PDP/PEP component, not as a complete
> ZTA.

---

## Current code and data

- Canonical code: `modules/email_security/engine/scanners/psycho_linguistic_profiler.py`
- Settings: `modules/email_security/engine/core/settings.py`
- Curated PLSF corpus: `modules/email_security/data/emails_plsf.csv`
- VSDE corpus: `modules/email_security/data/emails_vsde.csv`
- Main 152-sample metrics: `modules/email_security/data/mcc_results.json`
- Separate LLM run: `03_Code_and_Data/output_real/`

Repository: **https://github.com/waheeb71/zero-trust-email-bec**

---

## Note on the unavailable original snapshot

The old code snapshot and the original 60-email file were stored on the laptop of
our colleague Asad, which was stolen. Our laboratory policy prohibited uploading
code or email data to cloud services, so no cloud backup existed. I take
responsibility for this version-control gap. To remediate it, I rebuilt the
pipeline, generated a new 60-email validation suite, and re-ran the evaluation;
the current code, prompts, raw outputs, and metrics are provided in the
repository. The new run is reported separately and does not alter the original
manuscript.
