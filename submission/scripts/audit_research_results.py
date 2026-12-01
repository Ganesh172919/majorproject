"""Reproduce saved metrics from raw rows, fitted preprocessors and 32 checkpoints.

Does not retrain or modify a checkpoint. Row-level evidence stays local.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import platform

import joblib
import numpy as np
import pandas as pd
from scipy.stats import beta, rankdata
from sklearn.base import clone
import torch

from common import (ROOT, OUT, CLASSICAL, NEURAL, frame, load_model, metrics,
                    scores, select_threshold)

FORBIDDEN = {"ClaimStatus", "ClaimLegitimacy", "ClaimID", "PatientID", "ProviderID",
             "DiagnosisCode", "ProcedureCode", "ProviderLocation"}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def main():
    torch.set_num_threads(2)
    source = ROOT / "Health Insurance Fraud Claims.xlsx"
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    manifest = json.loads((OUT / "results/run_manifest.json").read_text())
    require(digest == manifest["source_sha256"], "Workbook differs from historical training source")
    raw = pd.read_excel(source)
    data = frame(raw)
    labels = raw.ClaimLegitimacy.map({"Fraud": 1, "Legitimate": 0}).to_numpy()
    require(not pd.isna(labels).any(), "Unknown source outcome label")
    reported = pd.read_csv(OUT / "results/metrics.csv")
    predictions = pd.read_csv(OUT / "results/predictions.csv")
    require(not predictions.duplicated(["scenario", "model", "split", "source_row"]).any(),
            "Duplicate prediction keys")
    require(len(reported) == 128 and not reported.duplicated(["scenario", "model", "split", "policy"]).any(),
            "Expected exactly 128 unique metric rows")
    metric_json = json.loads((OUT / "results/metrics.json").read_text())
    json_by_key = {(r["scenario"], r["model"], r["split"], r["policy"]): r for r in metric_json}
    checks, checkpoint_records, test_rows = 0, [], []
    partitions = {}
    for scenario, feature_count in [("baseline", 29), ("intake", 28), ("no_amount", 27), ("temporal", 28)]:
        contract = json.loads((OUT / "models" / scenario / "contract.json").read_text())
        consumed = set(contract["numeric"] + contract["categorical"])
        require(not consumed & FORBIDDEN, f"Forbidden feature in {scenario}")
        require(contract["feature_count"] == feature_count, "Feature dimension changed")
        require(scenario == "baseline" or "Cluster" not in consumed, "Intake contains undocumented Cluster")
        require(scenario != "no_amount" or "ClaimAmount" not in consumed, "Amount ablation contains amount")
        prep = joblib.load(OUT / "models" / scenario / "preprocessor.joblib")
        selected_columns = {c for _, transformer, cols in prep.transformers_ if transformer != 'drop' for c in cols}
        require(selected_columns == consumed, "Contract differs from serialized preprocessor")
        split = pd.read_csv(OUT / "data" / f"{scenario}_split_manifest.csv")
        require(len(split) == len(raw) and split.source_row.is_unique, "Split overlap or incomplete coverage")
        require(set(split.source_row) == set(range(2, len(raw) + 2)), "Unexpected source row IDs")
        indices = {s: split.loc[split.split == s, "source_row"].to_numpy() - 2 for s in ["train", "val", "test"]}
        require(sum(map(len, indices.values())) == len(raw), "Unknown split assignment")
        partitions[scenario] = {s: ix.tolist() for s, ix in indices.items()}
        require(np.array_equal(split.claim_id.to_numpy(), raw.iloc[split.source_row.to_numpy() - 2].ClaimID.to_numpy()),
                "Source manifest ID mismatch")
        train_prep = clone(prep).fit(data.iloc[indices["train"]])
        arrays = {}
        for s, ix in indices.items():
            x = np.load(OUT / "data" / f"{scenario}_X_{s}.npy")
            y = np.load(OUT / "data" / f"{scenario}_y_{s}.npy")
            require(np.array_equal(y, labels[ix]), f"Saved labels differ from source: {scenario}/{s}")
            require(x.shape == (len(ix), feature_count), "Saved array shape mismatch")
            require(np.allclose(x, prep.transform(data.iloc[ix]), atol=1e-6), "Raw-to-array mismatch")
            require(np.allclose(x, train_prep.transform(data.iloc[ix]), atol=1e-6),
                    "Stored preprocessing differs from train-only fit")
            arrays[s] = x, y
        if scenario == "temporal":
            dates = pd.to_datetime(raw.ClaimDate)
            require(dates.iloc[indices["train"]].max() < dates.iloc[indices["val"]].min(), "Temporal train/val leakage")
            require(dates.iloc[indices["val"]].max() < dates.iloc[indices["test"]].min(), "Temporal val/test leakage")
        for name in CLASSICAL + NEURAL:
            model = load_model(scenario, name)
            max_error = 0.0
            for s in ["val", "test"]:
                subset = predictions.query("scenario == @scenario and model == @name and split == @s")
                require(np.array_equal(subset.source_row.to_numpy(), indices[s] + 2), "Prediction ordering mismatch")
                x, y = arrays[s]
                require(np.array_equal(subset.y.to_numpy(), y), "Prediction labels differ from raw source")
                actual = np.asarray(scores(model, x, name in NEURAL)).ravel()
                stored = subset.score.to_numpy()
                require(np.isfinite(actual).all() and ((0 <= actual) & (actual <= 1)).all(), "Invalid model score")
                error = float(np.max(np.abs(actual - stored)))
                max_error = max(max_error, error)
                require(error <= 2e-6, f"Checkpoint score drift: {scenario}/{name}/{s}: {error}")
                if s == "val":
                    threshold = select_threshold(y, stored)
                for policy, expected in [("default", .5), ("validation_f1", threshold)]:
                    row = reported.query("scenario == @scenario and model == @name and split == @s and policy == @policy")
                    require(len(row) == 1, "Missing/duplicate metric row")
                    row = row.iloc[0]
                    require(np.isclose(row.threshold, expected, rtol=0, atol=1e-12), "Threshold not selected from validation")
                    calculated = metrics(y, stored, expected)
                    for key, value in calculated.items():
                        require(np.isclose(row[key], value, rtol=0, atol=1e-10), f"Metric drift: {key}")
                        require(np.isclose(json_by_key[(scenario, name, s, policy)][key], value, rtol=0, atol=1e-10),
                                "metrics.json differs from CSV/predictions")
                    # Independent rank-sum AUC and stepwise AP, including tied scores.
                    n1 = int(y.sum()); n0 = len(y) - n1
                    auc = (rankdata(stored)[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
                    order = np.argsort(-stored, kind="stable")
                    ends = np.r_[np.flatnonzero(np.diff(stored[order])), len(y) - 1]
                    tp = np.cumsum(y[order])[ends]
                    ap = np.sum(np.diff(np.r_[0, tp / n1]) * tp / (ends + 1))
                    require(np.isclose(auc, row.roc_auc, atol=1e-10), "Independent AUC mismatch")
                    require(np.isclose(ap, row.ap, atol=1e-10), "Independent AP mismatch")
                    checks += 1
                    if s == "test" and policy == "validation_f1":
                        tp_count, fn_count = calculated["tp"], calculated["fn"]
                        positives = tp_count + fn_count
                        ci = [float(beta.ppf(.025, tp_count, fn_count + 1)) if tp_count else 0.,
                              float(beta.ppf(.975, tp_count + 1, fn_count)) if fn_count else 1.]
                        test_rows.append(dict(scenario=scenario, model=name, n=len(y), positives=positives,
                                              feature_count=feature_count, **calculated, recall_exact_95ci=ci))
            checkpoint = OUT / "models" / scenario / (name + (".pt" if name in NEURAL else ".joblib"))
            checkpoint_records.append(dict(scenario=scenario, model=name, sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
                                           maximum_score_error=max_error))
            print(f"Verified {scenario}/{name}", flush=True)
    require(partitions["baseline"] == partitions["intake"] == partitions["no_amount"], "Feature ablations use different rows")
    selection = json.loads((OUT / "results/selection.json").read_text())
    val = reported.query("scenario == 'intake' and split == 'val' and policy == 'validation_f1'").copy()
    val["ap_rank"] = val.ap.round(12)
    val["priority"] = val.model.map({name: i for i, name in enumerate(CLASSICAL + NEURAL)})
    chosen = val.sort_values(["ap_rank", "f1", "priority"], ascending=[False, False, True]).iloc[0]
    require(chosen.model == selection["model"] and np.isclose(chosen.threshold, selection["threshold"]),
            "Deployment selection differs from validation-only policy")
    result = dict(verified_at_utc=datetime.now(timezone.utc).isoformat(), status="passed",
                  source_sha256=digest, rows=len(raw), fraud_labels=int(labels.sum()),
                  metric_rows_verified=checks, checkpoints_verified=len(checkpoint_records),
                  preprocessing="All regimes match a fresh train-only preprocessing fit; saved arrays match raw rows.",
                  thresholds="Validation-only F1 threshold selection verified for all 32 checkpoints.",
                  selection=selection, checkpoints=checkpoint_records, test_results=test_rows,
                  runtime=dict(python=platform.python_version(), packages={p: importlib.metadata.version(p)
                               for p in ["numpy", "pandas", "scikit-learn", "xgboost", "torch", "joblib"]}),
                  limitations=["One source workbook; clinical provenance and redistribution rights unverified.",
                               "Historical test reuse: retrospective internal benchmark, not an untouched prospective test.",
                               "Exact binomial recall intervals condition on observed labels; no external validity inference.",
                               "The separate modern_baseline.json reports a CPU-constrained TabM comparison when available. "
                               "TabPFN and external state-of-the-art superiority remain unmeasured.",
                               "Cloud availability reports are archived observations, not re-run by this offline audit."])
    (OUT / "results/research_verification.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ["status", "metric_rows_verified", "checkpoints_verified", "selection"]}, indent=2))


if __name__ == "__main__":
    main()
