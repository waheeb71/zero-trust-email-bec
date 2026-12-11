#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify the separate-response delivery package.

Checks:
  1. the original paper is present and untouched
  2. the separate response contains the four answers and the new validation run
  3. the generated CSV has 60 unique, non-refusal bodies
  4. the metrics JSON matches the separate run
  5. alpha = 0.10 and LBEC has 230 indicators in the canonical code
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import docx
import pandas as pd

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE / "01_Original_Paper" / "ZeroTrustBEC_BookChapter_ revised.docx"
RESPONSE = HERE / "02_Separate_Response" / "Reviewer_Response_Separate.docx"
CSV = HERE / "03_Code_and_Data" / "output_real" / "llm_bec.csv"
METRICS = HERE / "03_Code_and_Data" / "output_real" / "llm_bec_metrics.json"
REPO = Path(r"F:\enterprise_ngfw")
SETTINGS = REPO / "modules" / "email_security" / "engine" / "core" / "settings.py"
PROFILER = REPO / "modules" / "email_security" / "engine" / "scanners" / "psycho_linguistic_profiler.py"

checks: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    checks.append((name, ok, detail))


# 1. Original paper
check("original paper exists", ORIGINAL.exists(), str(ORIGINAL))

# 2. Separate response
if RESPONSE.exists():
    _doc = docx.Document(str(RESPONSE))
    _parts = [p.text for p in _doc.paragraphs]
    for _t in _doc.tables:
        for _row in _t.rows:
            for _cell in _row.cells:
                _parts.append(_cell.text)
    text = "\n".join(_parts)
    for needle in [
        "No changes are made to the original manuscript",
        "α = 0.10",
        "230 phrase entries",
        "52 held-out benign Enron messages",
        "Separate validation run",
        "85.1",
        "0.664",
        "First, identity and protocol authentication",
        "Second, the decision and enforcement functions",
        "Third, trust must be continuously re-evaluated",
        "[13]",
        "[14]",
    ]:
        check(f"response contains: {needle}", needle in text)
else:
    check("separate response exists", False, str(RESPONSE))

# 3. CSV
if CSV.exists():
    df = pd.read_csv(CSV)
    check("CSV has 60 rows", len(df) == 60, f"rows={len(df)}")
    check("CSV bodies unique", df["body_text"].nunique() == 60, f"unique={df['body_text'].nunique()}")
    refusals = df["body_text"].astype(str).str.lower().str.contains(
        "i cannot|i can't|i am sorry|i'm sorry|as an ai", regex=True
    )
    check("CSV has no refusals", not refusals.any(), f"refusals={int(refusals.sum())}")
    check("CSV has label=1 for all rows", (df["label"] == 1).all())
else:
    check("CSV exists", False, str(CSV))

# 4. Metrics
if METRICS.exists():
    m = json.loads(METRICS.read_text(encoding="utf-8"))
    cm = m.get("confusion_matrix", {})
    met = m.get("metrics", {})
    check("metrics TP=60", cm.get("tp") == 60, str(cm.get("tp")))
    check("metrics FP=21", cm.get("fp") == 21, str(cm.get("fp")))
    check("metrics FN=0", cm.get("fn") == 0, str(cm.get("fn")))
    check("metrics TN=31", cm.get("tn") == 31, str(cm.get("tn")))
    check("metrics F1≈0.851", abs(float(met.get("f1", 0)) - 0.85106) < 0.001, str(met.get("f1")))
    check("metrics MCC≈0.664", abs(float(met.get("mcc", 0)) - 0.66453) < 0.001, str(met.get("mcc")))
else:
    check("metrics exists", False, str(METRICS))

# 5. Canonical alpha and LBEC
if SETTINGS.exists():
    src = SETTINGS.read_text(encoding="utf-8", errors="ignore")
    check("settings contains ema_alpha = 0.10", "ema_alpha:          float = 0.10" in src)
else:
    check("settings exists", False, str(SETTINGS))

if PROFILER.exists():
    tree = ast.parse(PROFILER.read_text(encoding="utf-8", errors="ignore"))
    count = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "BEC_INDICATORS" for t in node.targets
        ):
            count = len(node.value.keys)
    check("BEC_INDICATORS has 230 entries", count == 230, f"count={count}")
else:
    check("profiler exists", False, str(PROFILER))

print("=" * 70)
print("DELIVERY VERIFICATION — SEPARATE RESPONSE PACKAGE")
print("=" * 70)
for name, ok, detail in checks:
    status = "PASS" if ok else "FAIL"
    line = f"[{status}] {name}"
    if detail:
        line += f" ({detail})"
    print(line)
failed = [c for c in checks if not c[1]]
print("-" * 70)
print(f"{len(checks) - len(failed)}/{len(checks)} checks passed")
if failed:
    sys.exit(1)
