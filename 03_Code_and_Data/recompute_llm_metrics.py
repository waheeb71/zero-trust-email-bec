#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recompute the Section 5.1.1 LLM-BEC robustness metrics.

This script is deliberately independent of the SQLite profile store. It rebuilds
the four Enron sender profiles from the 800 benign seed messages with the same
EMA rule used in production (alpha = 0.10), then scores:

  * the 52 held-out benign Enron messages in the primary test pool, and
  * a user-supplied CSV of LLM-generated BEC messages (60 rows in the chapter).

The output contains the confusion matrix, precision, recall, F1, MCC, and the
mean semantic/lexical scores. Use it to verify or replace the values in
Section 5.1.1 of the chapter.

Example
-------
python modules/email_security/training_pipeline/recompute_llm_metrics.py \
    --llm-csv path/to/llm_bec.csv

The LLM CSV must contain a text column named body, body_text, or text, and a
sender column named sender, target_sender, executive, recipient, or to. If the
sender column is missing, pass --default-sender with one of the four Enron
addresses; otherwise the script stops rather than guessing.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    precision_score,
    recall_score,
)

_ENV_ROOT = os.environ.get("NGFW_REPO", "")
if _ENV_ROOT and (Path(_ENV_ROOT) / "modules" / "email_security").exists():
    ROOT = Path(_ENV_ROOT)
elif (Path(r"F:\enterprise_ngfw") / "modules" / "email_security").exists():
    ROOT = Path(r"F:\enterprise_ngfw")
else:
    ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from modules.email_security.engine.scanners.psycho_linguistic_profiler import (  # noqa: E402
    PsychoLinguisticProfiler,
)

DEFAULT_PLSF = ROOT / "modules" / "email_security" / "data" / "emails_plsf.csv"
DEFAULT_MODEL = ROOT / "modules" / "email_security" / "models" / "all-MiniLM-L6-v2"

TEXT_CANDIDATES = ("body_text", "body", "text", "message", "content", "email_body")
SENDER_CANDIDATES = ("sender", "target_sender", "executive", "recipient", "to")


def find_column(df: pd.DataFrame, candidates: tuple[str, ...]) -> str | None:
    lower = {str(c).strip().lower(): c for c in df.columns}
    for name in candidates:
        if name in lower:
            return lower[name]
    return None


def resolve_sender(value: str, profiles: dict[str, np.ndarray]) -> str:
    """Map a free-form sender label to one of the four profile keys."""
    raw = str(value).strip()
    if raw in profiles:
        return raw
    low = raw.lower()
    for key in profiles:
        if low == key.lower():
            return key
    for key in profiles:
        local = key.split("@")[0].lower()
        if low == local or low in key.lower() or local in low:
            return key
    # Last-name fallback: "Jeff Dasovich" -> jeff.dasovich@enron.com
    for key in profiles:
        local = key.split("@")[0].lower()
        parts = local.replace(".", " ").split()
        if parts and all(p in low for p in parts):
            return key
    raise ValueError(
        f"Unknown sender {value!r}. Known senders: {sorted(profiles)}. "
        "Add a valid sender column or use --default-sender."
    )


def ema_profile(vectors: np.ndarray, alpha: float) -> np.ndarray:
    base = vectors[0].astype(np.float64).copy()
    for vec in vectors[1:]:
        base = alpha * vec.astype(np.float64) + (1.0 - alpha) * base
    return base


def cosine_distance(a: np.ndarray, b: np.ndarray) -> float:
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 1.0
    sim = float(np.dot(a, b) / denom)
    return 1.0 - max(sim, 0.0)


def lexical_score(text: str) -> float:
    """Same exact-substring, summed-weight, clipped rule as the engine."""
    lower = str(text).lower()
    risk = 0.0
    for phrase, weight in PsychoLinguisticProfiler.BEC_INDICATORS.items():
        if phrase in lower:
            risk += weight
    return min(risk, 1.0)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--plsf-csv", type=Path, default=DEFAULT_PLSF)
    ap.add_argument("--llm-csv", type=Path, required=True)
    ap.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL)
    ap.add_argument("--alpha", type=float, default=0.10)
    ap.add_argument("--lambda-opt", type=float, default=0.240)
    ap.add_argument("--w-semantic", type=float, default=0.40)
    ap.add_argument("--w-lexical", type=float, default=0.60)
    ap.add_argument("--default-sender", default=None,
                    help="Sender to use when the LLM CSV has no sender column.")
    ap.add_argument("--limit-seeds", type=int, default=0,
                    help="Debug only: use the first N seed messages per sender.")
    ap.add_argument("--out", type=Path, default=None,
                    help="Optional JSON output path.")
    args = ap.parse_args()

    def load_encoder(model_dir: Path):
        """Return a function encode(list[str], label) -> np.ndarray."""
        try:
            from sentence_transformers import SentenceTransformer

            st_model = SentenceTransformer(str(model_dir))

            def encode_st(texts: list[str], label: str) -> np.ndarray:
                if not texts:
                    return np.empty((0, st_model.get_sentence_embedding_dimension()))
                print(f"Encoding {len(texts)} {label} messages ...", file=sys.stderr)
                return st_model.encode(
                    texts,
                    batch_size=32,
                    show_progress_bar=len(texts) > 50,
                    convert_to_numpy=True,
                    normalize_embeddings=False,
                )

            return encode_st
        except Exception as exc:  # broken/incompatible install -> transformers fallback
            print(
                f"sentence-transformers unavailable ({exc}); falling back to transformers.",
                file=sys.stderr,
            )

        try:
            import torch
            from transformers import AutoModel, AutoTokenizer
        except ImportError as exc:
            raise SystemExit(
                "Install sentence-transformers, or transformers+torch, to encode the emails."
            ) from exc

        tokenizer = AutoTokenizer.from_pretrained(str(model_dir))
        net = AutoModel.from_pretrained(str(model_dir))
        net.eval()
        hidden = int(getattr(net.config, "hidden_size", 384))

        def encode_hf(texts: list[str], label: str) -> np.ndarray:
            if not texts:
                return np.empty((0, hidden))
            print(f"Encoding {len(texts)} {label} messages ...", file=sys.stderr)
            chunks = []
            for start in range(0, len(texts), 32):
                batch = tokenizer(
                    texts[start:start + 32],
                    padding=True,
                    truncation=True,
                    max_length=512,
                    return_tensors="pt",
                )
                with torch.no_grad():
                    output = net(**batch)
                mask = batch["attention_mask"].unsqueeze(-1).float()
                pooled = (output.last_hidden_state * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
                chunks.append(pooled.cpu().numpy())
            return np.vstack(chunks)

        return encode_hf

    encode = load_encoder(args.model_dir)

    df = pd.read_csv(args.plsf_csv)
    required = {"sender", "label", "is_profile_seed"}
    if not required.issubset(df.columns):
        raise SystemExit(f"{args.plsf_csv} must contain {sorted(required)}")

    text_col = find_column(df, TEXT_CANDIDATES)
    if text_col is None:
        raise SystemExit(f"No text column in {args.plsf_csv}: {list(df.columns)}")

    df[text_col] = df[text_col].fillna("").astype(str)
    df["label"] = pd.to_numeric(df["label"], errors="coerce").fillna(0).astype(int)
    df["is_profile_seed"] = pd.to_numeric(df["is_profile_seed"], errors="coerce").fillna(0).astype(int)

    seeds = df[(df["label"] == 0) & (df["is_profile_seed"] == 1)].copy()
    benign = df[(df["label"] == 0) & (df["is_profile_seed"] == 0)].copy()
    if benign.empty:
        raise SystemExit("No held-out benign rows (label=0, is_profile_seed=0) found.")

    # Keep chronological order when a usable date column exists.
    if "date" in seeds.columns:
        seeds["_dt"] = pd.to_datetime(seeds["date"], errors="coerce", utc=True)
        if seeds["_dt"].notna().any():
            seeds = seeds.sort_values("_dt", na_position="last")

    llm = pd.read_csv(args.llm_csv)
    llm_text_col = find_column(llm, TEXT_CANDIDATES)
    if llm_text_col is None:
        raise SystemExit(f"No text column in {args.llm_csv}: {list(llm.columns)}")
    llm[llm_text_col] = llm[llm_text_col].fillna("").astype(str)

    llm_sender_col = find_column(llm, SENDER_CANDIDATES)
    if llm_sender_col is None and not args.default_sender:
        raise SystemExit(
            f"No sender column in {args.llm_csv}: {list(llm.columns)}. "
            "Pass --default-sender or add one of " + ", ".join(SENDER_CANDIDATES) + "."
        )
    if llm_sender_col is None:
        llm["_sender"] = args.default_sender
        llm_sender_col = "_sender"

    print(f"Loading encoder from {args.model_dir} ...", file=sys.stderr)

    profiles: dict[str, np.ndarray] = {}
    for sender, group in seeds.groupby("sender"):
        if args.limit_seeds:
            group = group.head(args.limit_seeds)
        vectors = encode(group[text_col].tolist(), f"seed ({sender})")
        if len(vectors) == 0:
            continue
        profiles[str(sender)] = ema_profile(vectors, args.alpha)
    if not profiles:
        raise SystemExit("No sender profiles could be built from the seed rows.")
    print(f"Built {len(profiles)} sender profiles.", file=sys.stderr)

    benign_senders = [resolve_sender(s, profiles) for s in benign["sender"]]
    llm_senders = [resolve_sender(s, profiles) for s in llm[llm_sender_col]]
    benign_vecs = encode(benign[text_col].tolist(), "held-out benign")
    llm_vecs = encode(llm[llm_text_col].tolist(), "LLM-BEC")

    def score_rows(texts, vectors, senders) -> list[dict]:
        rows = []
        for text, vec, sender in zip(texts, vectors, senders):
            dc = cosine_distance(vec, profiles[sender])
            lb = lexical_score(text)
            composite = args.w_semantic * dc + args.w_lexical * lb
            rows.append({
                "sender": sender,
                "dc": dc,
                "lbec": lb,
                "composite": composite,
                "pred": int(composite > args.lambda_opt),
            })
        return rows

    benign_rows = score_rows(benign[text_col].tolist(), benign_vecs, benign_senders)
    llm_rows = score_rows(llm[llm_text_col].tolist(), llm_vecs, llm_senders)

    y_true = [0] * len(benign_rows) + [1] * len(llm_rows)
    y_pred = [r["pred"] for r in benign_rows] + [r["pred"] for r in llm_rows]
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()

    result = {
        "settings": {
            "alpha": args.alpha,
            "lambda_opt": args.lambda_opt,
            "w_semantic": args.w_semantic,
            "w_lexical": args.w_lexical,
            "plsf_csv": str(args.plsf_csv),
            "llm_csv": str(args.llm_csv),
            "model_dir": str(args.model_dir),
        },
        "counts": {
            "seed_messages": int(
                sum(min(len(group), args.limit_seeds) if args.limit_seeds else len(group)
                    for _, group in seeds.groupby("sender"))
            ),
            "benign_test": int(len(benign_rows)),
            "llm_bec": int(len(llm_rows)),
        },
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "metrics": {
            "precision": float(precision_score(y_true, y_pred, zero_division=0)),
            "recall": float(recall_score(y_true, y_pred, zero_division=0)),
            "f1": float(f1_score(y_true, y_pred, zero_division=0)),
            "mcc": float(matthews_corrcoef(y_true, y_pred)) if len(set(y_true)) > 1 else 0.0,
        },
        "means": {
            "llm_dc": float(np.mean([r["dc"] for r in llm_rows])) if llm_rows else None,
            "llm_lbec": float(np.mean([r["lbec"] for r in llm_rows])) if llm_rows else None,
            "benign_lbec": float(np.mean([r["lbec"] for r in benign_rows])) if benign_rows else None,
        },
        "semantic_only": {
            "recall_at_lambda": float(
                np.mean([r["dc"] > args.lambda_opt for r in llm_rows])
            ) if llm_rows else None,
            "mean_dc": float(np.mean([r["dc"] for r in llm_rows])) if llm_rows else None,
        },
    }

    print(json.dumps(result, indent=2))
    if args.out:
        args.out.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"Wrote {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
