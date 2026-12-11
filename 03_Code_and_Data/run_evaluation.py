#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recompute the LLM-BEC metrics from this delivery folder.

The local ``recompute_llm_metrics.py`` is used. It falls back to the repository
at ``F:\\enterprise_ngfw`` for the sentence-transformer model and the seed
corpus; override with ``--repo`` or the ``NGFW_REPO`` environment variable.

Example:
  python run_evaluation.py
  python run_evaluation.py --repo F:\\enterprise_ngfw
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

DEFAULT_REPO = Path(r"F:\enterprise_ngfw")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, default=DEFAULT_REPO)
    ap.add_argument("--llm-csv", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    here = Path(__file__).resolve().parent
    llm_csv = args.llm_csv or (here / "output_real" / "llm_bec.csv")
    out = args.out or (here / "output_real" / "llm_bec_metrics_recomputed.json")
    script = here / "recompute_llm_metrics.py"

    if not script.exists():
        raise SystemExit(f"Evaluation script not found: {script}")
    if not llm_csv.exists():
        raise SystemExit(f"LLM CSV not found: {llm_csv}")

    env = os.environ.copy()
    env["NGFW_REPO"] = str(args.repo)
    cmd = [sys.executable, str(script), "--llm-csv", str(llm_csv), "--out", str(out)]
    print("Running:", " ".join(cmd))
    raise SystemExit(subprocess.call(cmd, env=env))


if __name__ == "__main__":
    main()
