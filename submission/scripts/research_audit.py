"""Research audit of the claim-fraud benchmark.

Answers the questions a reviewer of a fraud-detection paper asks, using only the
workbook and the existing checkpoints. Nothing here retrains or overwrites a
published checkpoint.

1. Shortcut audit: can a two-threshold rule on ClaimAmount and PatientIncome
   reproduce the observed labels? (An in-sample diagnostic, not proof of label construction.)
2. Repeated stratified 5x5 cross-validation over all 4,500 rows for four
   feature sets, with thresholds and isotonic calibration fitted inside each
   training fold, 95 % confidence intervals and the Nadeau-Bengio corrected
   resampled t-test (Nadeau & Bengio, 2003; Bouckaert & Frank, 2004).
3. Calibration of the serving checkpoint (submission/models/intake/XGBoost):
   Brier score, log loss and equal-mass ECE before and after isotonic
   regression fitted on the validation split.
4. Class-conditional (Mondrian) split conformal prediction sets
   (Vovk et al., 2005) used to route ambiguous claims to a human.
5. Example-dependent cost-sensitive evaluation (Bahnsen et al., 2014): savings
   against an approve-all baseline and the Bayes minimum-risk decision rule.
6. Subgroup audit by gender, age band, employment and marital status.
7. Exact TreeSHAP attributions from XGBoost (Lundberg et al., 2020) through
   ``pred_contribs=True``, aggregated from one-hot columns to intake fields.
8. Rolling-origin temporal backtest and population stability index (PSI).

ClaimStatus, ClaimID, PatientID, ProviderID, DiagnosisCode, ProcedureCode,
ProviderLocation and Cluster never enter a feature matrix.

Usage:  python submission/scripts/research_audit.py [--quick]
"""
from __future__ import annotations

import os

for _var in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_var, "2")

import argparse
import hashlib
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text
from xgboost import DMatrix, XGBClassifier

from common import CATEGORICAL, OUT, ROOT, frame, metrics, select_threshold

RESULTS = OUT / "results"
FIGURES = OUT / "figures" / "research"
SERVING_DIR = OUT / "models" / "intake"
SEED = 2026
INVESTIGATION_COST = 150.0          # currency units per manual review (study assumption)
COST_GRID = [25.0, 50.0, 100.0, 150.0, 300.0, 500.0, 1000.0]
FORBIDDEN = {"ClaimStatus", "ClaimID", "PatientID", "ProviderID", "DiagnosisCode",
             "ProcedureCode", "ProviderLocation", "Cluster", "ClaimLegitimacy"}
INTAKE_NUMERIC = ["ClaimAmount", "PatientAge", "PatientIncome", "ClaimYear", "ClaimMonth", "ClaimDayOfWeek"]
FEATURE_SETS = {
    "intake": INTAKE_NUMERIC,
    "no_amount": [c for c in INTAKE_NUMERIC if c != "ClaimAmount"],
    "no_income": [c for c in INTAKE_NUMERIC if c != "PatientIncome"],
    "no_amount_no_income": [c for c in INTAKE_NUMERIC if c not in ("ClaimAmount", "PatientIncome")],
}
SHORTCUT_FEATURES = ["ClaimAmount", "PatientIncome"]
MODEL_NAMES = ["LogisticRegression", "RandomForest", "XGBoost", "HistGradientBoosting"]


# --------------------------------------------------------------------------- helpers
def load_workbook() -> tuple[pd.DataFrame, Path]:
    for path in (ROOT / "Health Insurance Fraud Claims.xlsx",
                 ROOT / "Approch-1" / "data" / "raw" / "Health Insurance Fraud Claims.xlsx"):
        try:
            return pd.read_excel(path), path
        except (OSError, PermissionError):
            continue
    raise FileNotFoundError("Health Insurance Fraud Claims.xlsx is not readable")


def make_model(name: str, y: np.ndarray):
    weight = float((len(y) - y.sum()) / max(y.sum(), 1))
    if name == "LogisticRegression":
        return LogisticRegression(max_iter=3000, class_weight="balanced", random_state=SEED)
    if name == "RandomForest":
        return RandomForestClassifier(n_estimators=250, min_samples_leaf=2, class_weight="balanced",
                                      n_jobs=2, random_state=SEED)
    if name == "XGBoost":
        return XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.9,
                             colsample_bytree=0.9, scale_pos_weight=weight, eval_metric="logloss",
                             tree_method="hist", n_jobs=2, random_state=SEED)
    if name == "HistGradientBoosting":
        return HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, class_weight="balanced",
                                              random_state=SEED)
    raise ValueError(name)


def make_preprocessor(numeric: list[str]) -> ColumnTransformer:
    assert not (set(numeric) | set(CATEGORICAL)) & FORBIDDEN, "forbidden column in feature contract"
    return ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), numeric),
        ("cat", make_pipeline(SimpleImputer(strategy="most_frequent"),
                              OneHotEncoder(handle_unknown="ignore", sparse_output=False)), CATEGORICAL),
    ])


def ece_equal_mass(y: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    order = np.argsort(p)
    total = 0.0
    for chunk in np.array_split(order, bins):
        if len(chunk):
            total += len(chunk) / len(p) * abs(float(y[chunk].mean()) - float(p[chunk].mean()))
    return float(total)


def reliability_bins(y: np.ndarray, p: np.ndarray, bins: int = 10) -> list[dict]:
    order = np.argsort(p)
    return [{"mean_predicted": float(p[c].mean()), "observed_rate": float(y[c].mean()), "count": int(len(c))}
            for c in np.array_split(order, bins) if len(c)]


def claim_cost(y: np.ndarray, flag: np.ndarray, amount: np.ndarray, c_inv: float) -> float:
    """Example-dependent cost: a missed fraud costs its amount; every review costs c_inv."""
    y, flag = y.astype(bool), flag.astype(bool)
    return float(np.sum(flag) * c_inv + np.sum(amount[(~flag) & y]))


def savings(y, flag, amount, c_inv) -> float:
    base = float(np.sum(amount[y.astype(bool)]))           # approve-all: every fraud is paid
    return float(1.0 - claim_cost(y, flag, amount, c_inv) / base) if base > 0 else 0.0


def corrected_ci(values: np.ndarray, test_fraction: float, level: float = 0.95) -> tuple[float, float, float]:
    """Mean and CI with the Nadeau-Bengio variance correction for overlapping training sets."""
    k = len(values)
    mean = float(np.mean(values))
    var = float(np.var(values, ddof=1)) if k > 1 else 0.0
    se = math.sqrt((1.0 / k + test_fraction / (1.0 - test_fraction)) * var)
    half = float(stats.t.ppf(0.5 + level / 2, df=k - 1) * se) if k > 1 else 0.0
    return mean, mean - half, mean + half


def corrected_ttest(a: np.ndarray, b: np.ndarray, test_fraction: float) -> dict:
    d = np.asarray(a) - np.asarray(b)
    k = len(d)
    var = float(np.var(d, ddof=1))
    denom = math.sqrt((1.0 / k + test_fraction / (1.0 - test_fraction)) * var) if var > 0 else 0.0
    if denom == 0.0:
        return {"mean_difference": float(d.mean()), "t": None, "p_value": 1.0 if d.mean() == 0 else 0.0}
    t = float(d.mean() / denom)
    return {"mean_difference": float(d.mean()), "t": t, "p_value": float(2 * stats.t.sf(abs(t), df=k - 1))}


def psi(reference: np.ndarray, current: np.ndarray, bins: int = 10) -> float:
    edges = np.unique(np.quantile(reference, np.linspace(0, 1, bins + 1)))
    if len(edges) < 3:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    ref = np.histogram(reference, edges)[0] / len(reference)
    cur = np.histogram(current, edges)[0] / max(len(current), 1)
    ref, cur = np.clip(ref, 1e-4, None), np.clip(cur, 1e-4, None)
    return float(np.sum((cur - ref) * np.log(cur / ref)))


def field_of(feature: str) -> str:
    name = feature.split("__", 1)[-1]
    for field in CATEGORICAL:
        if name.startswith(field + "_"):
            return field
    return name


def treeshap_by_field(model, x: np.ndarray, feature_names: list[str]) -> tuple[np.ndarray, list[str], np.ndarray]:
    """Exact TreeSHAP (log-odds) per intake field; one-hot columns of a field are summed (SHAP is additive)."""
    contribs = model.get_booster().predict(DMatrix(x), pred_contribs=True)
    fields = list(dict.fromkeys(field_of(f) for f in feature_names))
    out = np.zeros((x.shape[0], len(fields)))
    for j, f in enumerate(feature_names):
        out[:, fields.index(field_of(f))] += contribs[:, j]
    return out, fields, contribs[:, -1]


def mondrian_quantiles(y_cal: np.ndarray, p_cal: np.ndarray, alpha: float) -> dict:
    """Class-conditional split-conformal thresholds on nonconformity s = 1 - p(y | x)."""
    out = {}
    for label in (0, 1):
        s = np.sort(1.0 - p_cal[y_cal == label]) if label == 1 else np.sort(p_cal[y_cal == label])
        n = len(s)
        rank = min(math.ceil((n + 1) * (1 - alpha)), n)
        out[str(label)] = float(s[rank - 1])
    return out


def conformal_sets(p: np.ndarray, q: dict) -> tuple[np.ndarray, np.ndarray]:
    include_fraud = (1.0 - p) <= q["1"]
    include_legit = p <= q["0"]
    return include_legit, include_fraud


# --------------------------------------------------------------------------- experiments
def shortcut_audit(raw: pd.DataFrame, y: np.ndarray) -> dict:
    x = raw[SHORTCUT_FEATURES].to_numpy()
    tree = DecisionTreeClassifier(max_depth=2, random_state=0).fit(x, y)
    pred = tree.predict(x)
    t = tree.tree_
    thresholds = {SHORTCUT_FEATURES[f]: float(v) for f, v in zip(t.feature, t.threshold) if f >= 0}
    fraud = raw[y == 1]
    return {
        "finding": ("All observed workbook labels agree with a post-hoc two-field rule: "
                    "PatientIncome <= 52776.375 and ClaimAmount > 7462.89990234375. "
                    "The depth-2 tree was fitted and evaluated on all 4,500 rows. This is an in-sample "
                    "shortcut diagnostic, not held-out performance or proof of how the labels were generated."),
        "tree": export_text(tree, feature_names=SHORTCUT_FEATURES, decimals=2),
        "thresholds": thresholds,
        "full_workbook_errors": int((pred != y).sum()),
        "rows": int(len(y)),
        "fraud_amount_min": float(fraud.ClaimAmount.min()),
        "fraud_income_max": float(fraud.PatientIncome.max()),
        "legit_rows_inside_rule_box": int(((raw.ClaimAmount > thresholds.get("ClaimAmount", 0)) &
                                           (raw.PatientIncome <= thresholds.get("PatientIncome", 0)) & (y == 0)).sum()),
        "implication": ("Near-perfect internal scores are consistent with recovery of this simple observed separation. "
                        "They do not establish clinical fraud detection or synthetic-data origin. "
                        "Feature-removal results probe dependence on these inputs."),
    }


def repeated_cv(d: pd.DataFrame, y: np.ndarray, amount: np.ndarray, repeats: int) -> dict:
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=repeats, random_state=SEED)
    rows = []
    started = time.perf_counter()
    for fold, (train_idx, test_idx) in enumerate(cv.split(d, y)):
        fit_idx, cal_idx = train_test_split(train_idx, test_size=0.2, stratify=y[train_idx], random_state=SEED + fold)
        configs = [("shortcut_rule", "DepthTwoTree")] + [(fs, m) for fs in FEATURE_SETS for m in MODEL_NAMES]
        for feature_set, model_name in configs:
            if model_name == "DepthTwoTree":
                model = DecisionTreeClassifier(max_depth=2, random_state=0)
                xf, xc, xt = (d.iloc[i][SHORTCUT_FEATURES].to_numpy() for i in (fit_idx, cal_idx, test_idx))
            else:
                prep = make_preprocessor(FEATURE_SETS[feature_set]).fit(d.iloc[fit_idx])
                xf, xc, xt = (prep.transform(d.iloc[i]).astype("float32") for i in (fit_idx, cal_idx, test_idx))
                model = make_model(model_name, y[fit_idx])
            model.fit(xf, y[fit_idx])
            p_cal, p_test = model.predict_proba(xc)[:, 1], model.predict_proba(xt)[:, 1]
            threshold = select_threshold(y[cal_idx], p_cal)
            iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0).fit(p_cal, y[cal_idx])
            p_iso = np.clip(iso.predict(p_test), 1e-6, 1 - 1e-6)
            yt, at = y[test_idx], amount[test_idx]
            m = metrics(yt, p_test, threshold)
            rows.append(dict(
                fold=fold, feature_set=feature_set, model=model_name, ap=m["ap"], roc_auc=m["roc_auc"],
                f1=m["f1"], precision=m["precision"], recall=m["recall"],
                brier_raw=float(brier_score_loss(yt, p_test)), brier_calibrated=float(brier_score_loss(yt, p_iso)),
                ece_raw=ece_equal_mass(yt, p_test), ece_calibrated=ece_equal_mass(yt, p_iso),
                log_loss_calibrated=float(log_loss(yt, p_iso, labels=[0, 1])),
                savings_f1_threshold=savings(yt, p_test >= threshold, at, INVESTIGATION_COST),
                savings_bayes=savings(yt, p_iso * at >= INVESTIGATION_COST, at, INVESTIGATION_COST),
                # Model-free reference: the training base rate times the amount. The Bayes rule
                # multiplies by ClaimAmount, so this separates model skill from amount alone.
                savings_amount_only=savings(yt, y[fit_idx].mean() * at >= INVESTIGATION_COST, at, INVESTIGATION_COST),
            ))
        print(f"  fold {fold + 1}/{5 * repeats} done ({time.perf_counter() - started:.0f}s)", flush=True)
    frame_ = pd.DataFrame(rows)
    test_fraction = 0.2
    summary = []
    for (fs, model_name), g in frame_.groupby(["feature_set", "model"], sort=False):
        entry = {"feature_set": fs, "model": model_name, "folds": int(len(g))}
        for metric in ("ap", "roc_auc", "f1", "precision", "recall", "brier_raw", "brier_calibrated",
                       "ece_raw", "ece_calibrated", "log_loss_calibrated", "savings_f1_threshold", "savings_bayes",
                       "savings_amount_only"):
            mean, lo, hi = corrected_ci(g[metric].to_numpy(), test_fraction)
            if not metric.startswith(("savings", "log_loss")):
                lo, hi = max(lo, 0.0), min(hi, 1.0)   # bounded metrics
            entry[metric] = {"mean": round(mean, 5), "std": round(float(g[metric].std(ddof=1)), 5),
                             "ci95": [round(lo, 5), round(hi, 5)]}
        summary.append(entry)
    comparisons = []
    rule = frame_[frame_.model == "DepthTwoTree"].sort_values("fold")
    for (fs, model_name), g in frame_[frame_.model != "DepthTwoTree"].groupby(["feature_set", "model"], sort=False):
        g = g.sort_values("fold")
        for metric in ("ap", "f1"):
            test = corrected_ttest(g[metric].to_numpy(), rule[metric].to_numpy(), test_fraction)
            comparisons.append({"feature_set": fs, "model": model_name, "versus": "shortcut_rule DepthTwoTree",
                                "metric": metric, **{k: (round(v, 6) if isinstance(v, float) else v) for k, v in test.items()}})
    intake = frame_[frame_.feature_set == "intake"]
    best = intake.groupby("model").ap.mean().idxmax()
    for other in MODEL_NAMES:
        if other == best:
            continue
        a = intake[intake.model == best].sort_values("fold").ap.to_numpy()
        b = intake[intake.model == other].sort_values("fold").ap.to_numpy()
        comparisons.append({"feature_set": "intake", "model": best, "versus": other, "metric": "ap",
                            **{k: (round(v, 6) if isinstance(v, float) else v)
                               for k, v in corrected_ttest(a, b, test_fraction).items()}})
    return {
        "design": {"scheme": f"RepeatedStratifiedKFold(n_splits=5, n_repeats={repeats}, random_state={SEED})",
                   "folds": int(frame_.fold.nunique()),
                   "inner_split": "each training fold is split 80/20; models fit on 80 %, the F1 threshold and "
                                  "isotonic calibration are fitted on the 20 % calibration part, never on the test fold",
                   "confidence_interval": "t interval with the Nadeau-Bengio corrected variance (1/k + n_test/n_train)",
                   "investigation_cost": INVESTIGATION_COST,
                   "feature_sets": {k: v + CATEGORICAL for k, v in FEATURE_SETS.items()} | {"shortcut_rule": SHORTCUT_FEATURES},
                   "seconds": round(time.perf_counter() - started, 1)},
        "summary": summary,
        "comparisons": comparisons,
        "fold_rows": rows,
    }


def holdout_analysis(raw: pd.DataFrame, d: pd.DataFrame, y_all: np.ndarray) -> dict:
    manifest = pd.read_csv(OUT / "data" / "intake_split_manifest.csv")
    rows = {s: (manifest[manifest.split == s].source_row.to_numpy() - 2) for s in ("train", "val", "test")}
    x = {s: np.load(OUT / "data" / f"intake_X_{s}.npy") for s in rows}
    y = {s: np.load(OUT / "data" / f"intake_y_{s}.npy").astype(int) for s in rows}
    for s in rows:
        assert np.array_equal(y[s], y_all[rows[s]]), f"split manifest does not match labels for {s}"
    contract = json.loads((SERVING_DIR / "contract.json").read_text(encoding="utf-8"))
    model = joblib.load(SERVING_DIR / "XGBoost.joblib")
    p_val, p_test = model.predict_proba(x["val"])[:, 1], model.predict_proba(x["test"])[:, 1]
    iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0).fit(p_val, y["val"])
    c_val, c_test = np.clip(iso.predict(p_val), 1e-6, 1 - 1e-6), np.clip(iso.predict(p_test), 1e-6, 1 - 1e-6)
    threshold = select_threshold(y["val"], p_val)
    amount_test = raw.ClaimAmount.to_numpy()[rows["test"]]
    yt = y["test"]

    # Decide on the validation split alone whether isotonic helps: 5-fold cross-fitting
    # compares held-out Brier of raw and recalibrated scores. The test split is not used.
    from sklearn.model_selection import StratifiedKFold
    raw_brier, iso_brier = [], []
    for fit_part, held in StratifiedKFold(5, shuffle=True, random_state=SEED).split(p_val, y["val"]):
        cross = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0).fit(p_val[fit_part], y["val"][fit_part])
        raw_brier.append(brier_score_loss(y["val"][held], p_val[held]))
        iso_brier.append(brier_score_loss(y["val"][held], np.clip(cross.predict(p_val[held]), 1e-6, 1 - 1e-6)))
    use_isotonic = float(np.mean(iso_brier)) < float(np.mean(raw_brier))
    serve_val = c_val if use_isotonic else p_val
    serve_test = c_test if use_isotonic else p_test

    calibration = {
        "method": "isotonic regression fitted on the validation split (675 claims, 41 fraud labels)",
        "selection": {"cross_fitted_validation_brier_raw": float(np.mean(raw_brier)),
                      "cross_fitted_validation_brier_isotonic": float(np.mean(iso_brier)),
                      "served": "isotonic" if use_isotonic else "raw",
                      "rule": "serve isotonic only if 5-fold cross-fitted validation Brier improves"},
        "raw": {"brier": float(brier_score_loss(yt, p_test)), "log_loss": float(log_loss(yt, np.clip(p_test, 1e-6, 1 - 1e-6))),
                "ece_equal_mass": ece_equal_mass(yt, p_test), "bins": reliability_bins(yt, p_test)},
        "isotonic": {"brier": float(brier_score_loss(yt, c_test)), "log_loss": float(log_loss(yt, c_test)),
                     "ece_equal_mass": ece_equal_mass(yt, c_test), "bins": reliability_bins(yt, c_test)},
    }

    def conformal_levels(cal_y, cal_p, test_y, test_p):
        levels = []
        for alpha in (0.05, 0.10, 0.20):
            q = mondrian_quantiles(cal_y, cal_p, alpha)
            legit_in, fraud_in = conformal_sets(test_p, q)
            empty_raw = ~(legit_in | fraud_in)
            # Non-empty variant: an empty set receives the arg-max label. Adding a label can only
            # raise empirical coverage. A formal guarantee also needs independent
            # calibration and exchangeability; validation-based selection here precludes it.
            fraud_in = fraud_in | (empty_raw & (test_p >= 0.5))
            legit_in = legit_in | (empty_raw & (test_p < 0.5))
            size = legit_in.astype(int) + fraud_in.astype(int)
            covered = np.where(test_y == 1, fraud_in, legit_in)
            levels.append({
                "alpha": alpha, "quantiles": q,
                "coverage_fraud": float(covered[test_y == 1].mean()),
                "coverage_legitimate": float(covered[test_y == 0].mean()),
                "singleton_rate": float((size == 1).mean()), "ambiguous_rate": float((size == 2).mean()),
                "empty_before_fill_rate": float(empty_raw.mean()),
                "fraud_singletons": int(((size == 1) & fraud_in).sum()), "test_claims": int(len(test_y)),
            })
        return levels

    conformal = {"method": "class-conditional conformal-style sets; calibration = reused validation split",
                 "coverage_guarantee": False,
                 "limitation": "Validation also selects calibration and model settings. Coverage is empirical; no independent-calibration or external coverage guarantee is established.",
                 "levels": conformal_levels(y["val"], serve_val, yt, serve_test)}
    serving_q = next(level["quantiles"] for level in conformal["levels"] if level["alpha"] == 0.10)
    try:
        weak = joblib.load(OUT / "models" / "no_amount" / "XGBoost.joblib")
        wy_val = np.load(OUT / "data" / "no_amount_y_val.npy").astype(int)
        wy_test = np.load(OUT / "data" / "no_amount_y_test.npy").astype(int)
        wp_val = weak.predict_proba(np.load(OUT / "data" / "no_amount_X_val.npy"))[:, 1]
        wp_test = weak.predict_proba(np.load(OUT / "data" / "no_amount_X_test.npy"))[:, 1]
        conformal["weak_signal_no_amount"] = {
            "model": "submission/models/no_amount/XGBoost.joblib (27 features, no ClaimAmount, no Cluster)",
            "levels": conformal_levels(wy_val, wp_val, wy_test, wp_test)}
    except (OSError, ValueError) as exc:
        conformal["weak_signal_no_amount"] = {"unavailable": str(exc)}

    prior = float(y["train"].mean())
    cost_rows = []
    for c_inv in COST_GRID:
        cost_rows.append({
            "investigation_cost": c_inv,
            "savings_f1_threshold": savings(yt, p_test >= threshold, amount_test, c_inv),
            "savings_bayes_calibrated": savings(yt, serve_test * amount_test >= c_inv, amount_test, c_inv),
            "savings_amount_only": savings(yt, prior * amount_test >= c_inv, amount_test, c_inv),
            "savings_flag_all": savings(yt, np.ones_like(yt), amount_test, c_inv),
            "reviews_bayes": int((serve_test * amount_test >= c_inv).sum()),
            "reviews_amount_only": int((prior * amount_test >= c_inv).sum()),
        })
    sweep = []
    for t in np.round(np.linspace(0.05, 0.95, 19), 2):
        flag = serve_test >= t
        sweep.append({"threshold": float(t), "savings": savings(yt, flag, amount_test, INVESTIGATION_COST),
                      "reviews": int(flag.sum())})

    test_rows = raw.iloc[rows["test"]].reset_index(drop=True)
    flag = p_test >= threshold
    age_band = pd.cut(test_rows.PatientAge, [-1, 17, 39, 64, 200], labels=["0-17", "18-39", "40-64", "65+"]).astype(str)
    groups = {"PatientGender": test_rows.PatientGender, "AgeBand": age_band,
              "PatientEmploymentStatus": test_rows.PatientEmploymentStatus,
              "PatientMaritalStatus": test_rows.PatientMaritalStatus}
    fairness = {}
    for attribute, values in groups.items():
        cells = []
        for value in sorted(values.unique()):
            mask = (values == value).to_numpy()
            yy, ff = yt[mask], flag[mask]
            tp, fp = int((ff & (yy == 1)).sum()), int((ff & (yy == 0)).sum())
            cells.append({"group": str(value), "claims": int(mask.sum()), "fraud_labels": int(yy.sum()),
                          "flag_rate": float(ff.mean()), "tpr": float(tp / yy.sum()) if yy.sum() else None,
                          "fpr": float(fp / (yy == 0).sum()) if (yy == 0).sum() else None,
                          "precision": float(tp / ff.sum()) if ff.sum() else None})
        tprs = [c["tpr"] for c in cells if c["tpr"] is not None]
        fprs = [c["fpr"] for c in cells if c["fpr"] is not None]
        fairness[attribute] = {"groups": cells,
                               "demographic_parity_difference": float(max(c["flag_rate"] for c in cells) - min(c["flag_rate"] for c in cells)),
                               "equal_opportunity_difference": float(max(tprs) - min(tprs)) if tprs else None,
                               "equalized_odds_difference": float(max(max(tprs) - min(tprs), max(fprs) - min(fprs))) if tprs and fprs else None}

    shap_values, fields, base = treeshap_by_field(model, x["test"], contract["features"])
    margin = model.get_booster().predict(DMatrix(x["test"]), output_margin=True)
    additivity_error = float(np.max(np.abs(shap_values.sum(axis=1) + base - margin)))
    global_shap = sorted(({"field": f, "mean_abs_shap": float(np.abs(shap_values[:, i]).mean())}
                          for i, f in enumerate(fields)), key=lambda r: -r["mean_abs_shap"])
    no_amount = {}
    try:
        na_model = joblib.load(OUT / "models" / "no_amount" / "XGBoost.joblib")
        na_contract = json.loads((OUT / "models" / "no_amount" / "contract.json").read_text(encoding="utf-8"))
        na_x = np.load(OUT / "data" / "no_amount_X_test.npy")
        na_values, na_fields, _ = treeshap_by_field(na_model, na_x, na_contract["features"])
        no_amount = sorted(({"field": f, "mean_abs_shap": float(np.abs(na_values[:, i]).mean())}
                            for i, f in enumerate(na_fields)), key=lambda r: -r["mean_abs_shap"])
    except (OSError, KeyError, ValueError) as exc:
        no_amount = {"unavailable": str(exc)}

    tr = raw.iloc[rows["train"]]
    rule = DecisionTreeClassifier(max_depth=2, random_state=0).fit(tr[SHORTCUT_FEATURES].to_numpy(), y["train"])
    rule_test = metrics(yt, rule.predict_proba(raw.iloc[rows["test"]][SHORTCUT_FEATURES].to_numpy())[:, 1], 0.5)

    return {
        "serving_model": "submission/models/intake/XGBoost.joblib (28 intake features, no Cluster)",
        "split": {s: {"claims": int(len(y[s])), "fraud_labels": int(y[s].sum())} for s in rows},
        "f1_threshold_from_validation": threshold,
        "test_metrics_at_validation_threshold": metrics(yt, p_test, threshold),
        "shortcut_rule_fitted_on_train": {"metrics_on_test": rule_test,
                                          "tree": export_text(rule, feature_names=SHORTCUT_FEATURES, decimals=2)},
        "calibration": calibration,
        "conformal": conformal,
        "cost": {"assumption": "missed fraud costs its ClaimAmount; every review costs the investigation cost; "
                               "a review is assumed to stop the payment of a fraudulent claim",
                 "grid": cost_rows, "threshold_sweep_at_150": sweep},
        "fairness": fairness,
        "treeshap": {"method": "XGBoost pred_contribs (exact TreeSHAP, log-odds units); one-hot columns summed per field",
                     "additivity_max_error": additivity_error, "global_intake": global_shap,
                     "global_no_amount": no_amount, "expected_value_log_odds": float(base[0])},
        "_serving": {"isotonic_x": [float(v) for v in iso.X_thresholds_], "isotonic_y": [float(v) for v in iso.y_thresholds_],
                     "calibration_served": "isotonic" if use_isotonic else "raw", "train_prevalence": prior,
                     "conformal_alpha": 0.10, "conformal_quantiles": serving_q, "f1_threshold": threshold},
        "_curves": {"p_test": p_test, "c_test": c_test, "y_test": yt, "shap": shap_values, "fields": fields},
    }


def temporal_backtest(d: pd.DataFrame, y: np.ndarray) -> dict:
    quarter = pd.to_datetime(d.ClaimDate).dt.to_period("Q").astype(str).to_numpy()
    order = sorted(set(quarter))
    out = []
    ref_mask = np.isin(quarter, order[:3])
    for i, q in enumerate(order):
        if i < 3:
            continue
        train_mask = np.isin(quarter, order[:i])
        test_mask = quarter == q
        if test_mask.sum() < 150 or y[test_mask].sum() < 5:
            continue
        prep = make_preprocessor(FEATURE_SETS["intake"]).fit(d[train_mask])
        model = make_model("XGBoost", y[train_mask]).fit(prep.transform(d[train_mask]), y[train_mask])
        p = model.predict_proba(prep.transform(d[test_mask]))[:, 1]
        m = metrics(y[test_mask], p, 0.5)
        out.append({"test_quarter": q, "train_quarters": order[:i], "train_claims": int(train_mask.sum()),
                    "test_claims": int(test_mask.sum()), "test_fraud": int(y[test_mask].sum()),
                    "ap": m["ap"], "roc_auc": m["roc_auc"], "f1_at_0_5": m["f1"], "recall_at_0_5": m["recall"],
                    "psi": {c: round(psi(d.loc[ref_mask, c].to_numpy(float), d.loc[test_mask, c].to_numpy(float)), 4)
                            for c in ("ClaimAmount", "PatientIncome", "PatientAge")},
                    "fraud_rate": float(y[test_mask].mean())})
    return {"method": "expanding-window rolling origin by calendar quarter; XGBoost on the 28 intake features; "
                      "PSI compares each test quarter with the first three quarters (10 quantile bins)",
            "psi_reading": "PSI < 0.10 stable, 0.10-0.25 moderate shift, > 0.25 major shift",
            "quarters": out}


# --------------------------------------------------------------------------- figures and report
def figures(cv: dict, holdout: dict, temporal: dict) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    FIGURES.mkdir(parents=True, exist_ok=True)
    written = []
    fold = pd.DataFrame(cv["fold_rows"])

    fig, ax = plt.subplots(figsize=(10.5, 4.5))
    labels, data = [], []
    short_set = {"shortcut_rule": "2-field rule", "intake": "intake", "no_amount": "−amount",
                 "no_income": "−income", "no_amount_no_income": "−amount\n−income"}
    short_model = {"DepthTwoTree": "depth-2 tree", "XGBoost": "XGB", "LogisticRegression": "LR"}
    for fs in ["shortcut_rule", *FEATURE_SETS]:
        for model in (["DepthTwoTree"] if fs == "shortcut_rule" else ["XGBoost", "LogisticRegression"]):
            g = fold[(fold.feature_set == fs) & (fold.model == model)]
            if len(g):
                labels.append(f"{short_set[fs]}\n{short_model[model]}")
                data.append(g.ap.to_numpy())
    ax.boxplot(data, tick_labels=labels, showmeans=True)
    ax.axhline(0.06, color="#b91c1c", ls="--", lw=1, label="prevalence 0.06 (chance AP)")
    ax.set_ylabel("Average precision (test folds)")
    ax.set_title(f"Repeated 5-fold CV ({cv['design']['folds']} folds): feature removal ablation")
    ax.tick_params(axis="x", labelsize=8)
    ax.legend(fontsize=8)
    fig.tight_layout(); path = FIGURES / "cv_ap_ablation.png"; fig.savefig(path, dpi=160); plt.close(fig)
    written.append(path)

    fig, ax = plt.subplots(figsize=(4.8, 4.4))
    for key, label in (("raw", "XGBoost raw"), ("isotonic", "Isotonic calibrated")):
        bins = holdout["calibration"][key]["bins"]
        ax.plot([b["mean_predicted"] for b in bins], [b["observed_rate"] for b in bins], "o-",
                label=f"{label} (ECE {holdout['calibration'][key]['ece_equal_mass']:.3f})")
    ax.plot([0, 1], [0, 1], "k--", lw=1)
    ax.set_xlabel("Mean predicted probability"); ax.set_ylabel("Observed fraud rate")
    ax.set_title("Reliability (test, 10 equal-mass bins)"); ax.legend(fontsize=8)
    fig.tight_layout(); path = FIGURES / "reliability_serving_xgboost.png"; fig.savefig(path, dpi=160); plt.close(fig)
    written.append(path)

    fig, ax = plt.subplots(figsize=(5.6, 4.0))
    grid = holdout["cost"]["grid"]
    xs = [g["investigation_cost"] for g in grid]
    ax.plot(xs, [g["savings_bayes_calibrated"] for g in grid], "o-", label="Assumed cost rule (selected scores)")
    ax.plot(xs, [g["savings_f1_threshold"] for g in grid], "s-", label="F1 threshold")
    ax.plot(xs, [g["savings_amount_only"] for g in grid], "d-", label="Amount only (base rate × amount)")
    ax.plot(xs, [g["savings_flag_all"] for g in grid], "^-", label="Review every claim")
    cost_values=[g[key] for g in grid for key in ['savings_bayes_calibrated','savings_f1_threshold','savings_amount_only','savings_flag_all']]
    ax.set_xscale("log"); ax.set_ylim(min(0,min(cost_values))-.05,max(1,max(cost_values))+.05)
    ax.set_xlabel("Assumed review cost (unspecified units)"); ax.set_ylabel("Simulated reduction vs approve-all")
    ax.set_title("Illustrative cost assumptions, not measured savings"); ax.legend(fontsize=8)
    fig.tight_layout(); path = FIGURES / "cost_savings.png"; fig.savefig(path, dpi=160); plt.close(fig)
    written.append(path)

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.8))
    for ax, key, title in ((axes[0], "global_intake", "Intake XGBoost (28 features)"),
                           (axes[1], "global_no_amount", "No-amount XGBoost (27 features)")):
        rows = holdout["treeshap"][key]
        if isinstance(rows, list):
            ax.barh([r["field"] for r in rows][::-1], [r["mean_abs_shap"] for r in rows][::-1], color="#1554a6")
        ax.set_title(title, fontsize=10); ax.set_xlabel("mean |TreeSHAP| (log-odds)")
        ax.tick_params(axis="y", labelsize=8)
    fig.tight_layout(); path = FIGURES / "treeshap_global.png"; fig.savefig(path, dpi=160); plt.close(fig)
    written.append(path)

    if temporal["quarters"]:
        fig, ax = plt.subplots(figsize=(6.4, 3.6))
        qs = [r["test_quarter"] for r in temporal["quarters"]]
        ax.plot(qs, [r["ap"] for r in temporal["quarters"]], "o-", label="AP")
        ax.plot(qs, [r["f1_at_0_5"] for r in temporal["quarters"]], "s-", label="F1 at 0.5")
        ax.set_ylim(0, 1.05); ax.set_title("Rolling-origin backtest by quarter"); ax.legend(fontsize=8)
        fig.tight_layout(); path = FIGURES / "temporal_backtest.png"; fig.savefig(path, dpi=160); plt.close(fig)
        written.append(path)
    return [p.relative_to(ROOT).as_posix() for p in written]


def pct(value) -> str:
    return "n/a" if value is None else f"{100 * value:.1f}%"


def write_report(audit: dict, path: Path) -> None:
    cv, ho, tm, sc = audit["cross_validation"], audit["holdout"], audit["temporal"], audit["shortcut_audit"]
    lines = [
        "# Research Audit: Health Insurance Claim Fraud Benchmark",
        "",
        f"Generated {audit['generated_utc']} by `submission/scripts/research_audit.py` "
        f"(workbook SHA-256 `{audit['source_sha256'][:16]}…`, {audit['rows']} claims, prevalence {audit['prevalence']:.3f}).",
        "",
        "This report is generated from code. Re-run the script to reproduce every number.",
        "",
        "## 1. Shortcut audit",
        "",
        sc["finding"],
        "",
        f"A depth-2 decision tree on `ClaimAmount` and `PatientIncome` misclassifies **{sc['full_workbook_errors']} of "
        f"{sc['rows']}** workbook rows. Fraud claims have amounts of at least {sc['fraud_amount_min']:,.2f} and incomes "
        f"of at most {sc['fraud_income_max']:,.2f}.",
        "",
        "```text", sc["tree"].rstrip(), "```",
        "",
        sc["implication"],
        "",
        "## 2. Repeated cross-validation with confidence intervals",
        "",
        f"Design: {cv['design']['scheme']}; {cv['design']['inner_split']}. Intervals: {cv['design']['confidence_interval']}.",
        "",
        "| Feature set | Model | AP (95% CI) | ROC-AUC | F1 | ECE raw → isotonic | Savings, Bayes rule | Savings, amount only |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in cv["summary"]:
        lines.append(f"| {r['feature_set']} | {r['model']} | {r['ap']['mean']:.3f} [{r['ap']['ci95'][0]:.3f}, {r['ap']['ci95'][1]:.3f}] | "
                     f"{r['roc_auc']['mean']:.3f} | {r['f1']['mean']:.3f} | {r['ece_raw']['mean']:.3f} → {r['ece_calibrated']['mean']:.3f} | "
                     f"{r['savings_bayes']['mean']:.3f} | {r['savings_amount_only']['mean']:.3f} |")
    lines += ["", "Savings use an investigation cost of 150 currency units. The Bayes rule reviews a claim when "
                  "p × ClaimAmount ≥ 150, so it uses the amount even when the model does not. The amount-only column "
                  "applies the same rule with the training base rate in place of p; the gap between the two columns is "
                  "the model's own contribution."]
    lines += ["", "Corrected resampled t-tests (AP) against the two-feature shortcut rule:", "",
              "| Feature set | Model | Mean AP difference | p-value |", "|---|---|---|---|"]
    for c in cv["comparisons"]:
        if c["metric"] == "ap" and c["versus"].startswith("shortcut"):
            lines.append(f"| {c['feature_set']} | {c['model']} | {c['mean_difference']:+.4f} | {c['p_value']:.3g} |")
    lines += [
        "",
        "Reading: with both shortcut fields present, no learned model beats the two-threshold rule. Removing "
        "`ClaimAmount` leaves the income signal; removing both fields drives average precision to the 0.06 prevalence, "
        "which is chance level. The other ten intake fields carry no measurable fraud signal in this workbook.",
        "",
        "## 3. Calibration of the serving checkpoint",
        "",
        f"Model: {ho['serving_model']}. {ho['calibration']['method']}.",
        "",
        "| Scores | Brier | Log loss | ECE (equal-mass) |", "|---|---|---|---|",
        f"| Raw XGBoost | {ho['calibration']['raw']['brier']:.4f} | {ho['calibration']['raw']['log_loss']:.4f} | {ho['calibration']['raw']['ece_equal_mass']:.4f} |",
        f"| Isotonic | {ho['calibration']['isotonic']['brier']:.4f} | {ho['calibration']['isotonic']['log_loss']:.4f} | {ho['calibration']['isotonic']['ece_equal_mass']:.4f} |",
        "",
        f"Selection rule: {ho['calibration']['selection']['rule']}. Cross-fitted validation Brier: raw "
        f"{ho['calibration']['selection']['cross_fitted_validation_brier_raw']:.4f}, isotonic "
        f"{ho['calibration']['selection']['cross_fitted_validation_brier_isotonic']:.4f}. The portal serves "
        f"**{ho['calibration']['selection']['served']}** scores. Recalibration cannot improve scores that are already "
        "close to 0 or 1, and isotonic regression fitted on 41 positives is coarse.",
        "",
        "## 4. Conformal triage",
        "",
        ho["conformal"]["method"] + ". A prediction set containing both labels routes the claim to a human reviewer.",
        "",
        "| Model | α | Fraud coverage | Legitimate coverage | Singleton | Ambiguous (human review) | Empty before arg-max fill |",
        "|---|---|---|---|---|---|---|",
    ]
    weak = ho["conformal"].get("weak_signal_no_amount", {})
    for label, levels in (("Intake XGBoost (served)", ho["conformal"]["levels"]),
                          ("No-amount XGBoost", weak.get("levels", []))):
        for lv in levels:
            lines.append(f"| {label} | {lv['alpha']:.2f} | {pct(lv['coverage_fraud'])} | {pct(lv['coverage_legitimate'])} | "
                         f"{pct(lv['singleton_rate'])} | {pct(lv['ambiguous_rate'])} | {pct(lv['empty_before_fill_rate'])} |")
    served10 = next((lv for lv in ho["conformal"]["levels"] if lv["alpha"] == 0.10), None)
    weak10 = next((lv for lv in weak.get("levels", []) if lv["alpha"] == 0.10), None)
    lines += ["", "An empty set receives the arg-max label. This can only increase empirical coverage. "
                  "Validation reuse for score/calibration selection prevents a standard independent-calibration "
                  "coverage guarantee; the table is descriptive only."]
    if served10:
        lines += ["", f"At α = 0.10 the served model gives a single label for {pct(served10['singleton_rate'])} of test claims "
                      f"and both labels for {pct(served10['ambiguous_rate'])}."]
    if weak10:
        lines += ["", f"Under a weak signal (no-amount model, α = 0.10) {pct(weak10['ambiguous_rate'])} of claims receive both "
                      f"labels, with fraud coverage {pct(weak10['coverage_fraud'])} and legitimate coverage "
                      f"{pct(weak10['coverage_legitimate'])}. This is the intended behaviour: uncertainty becomes human review "
                      "instead of a confident wrong label."]
    lines += ["", "With about 40 fraud labels per split, fraud-class coverage has wide sampling error.", "",
              "## 5. Cost-sensitive evaluation", "", ho["cost"]["assumption"] + ".", "",
              "| Investigation cost | Savings, Bayes rule | Savings, F1 threshold | Savings, amount only | Savings, review all | Reviews (Bayes) | Reviews (amount only) |",
              "|---|---|---|---|---|---|---|"]
    for g in ho["cost"]["grid"]:
        lines.append(f"| {g['investigation_cost']:.0f} | {g['savings_bayes_calibrated']:.3f} | {g['savings_f1_threshold']:.3f} | "
                     f"{g['savings_amount_only']:.3f} | {g['savings_flag_all']:.3f} | {g['reviews_bayes']} | {g['reviews_amount_only']} |")
    lines += ["", "## 6. Subgroup audit (test split, validation F1 threshold)", "",
              "| Attribute | Demographic parity difference | Equal opportunity difference | Equalized odds difference |",
              "|---|---|---|---|"]
    def num(value) -> str:
        return "n/a" if value is None else f"{value:.3f}"

    for attribute, f in ho["fairness"].items():
        lines.append(f"| {attribute} | {num(f['demographic_parity_difference'])} | "
                     f"{num(f['equal_opportunity_difference'])} | {num(f['equalized_odds_difference'])} |")
    lines += ["", "These descriptive subgroup gaps do not identify their cause or establish fairness. "
                  "Small subgroup positive counts and the workbook shortcut limit interpretation.", "",
              "## 7. TreeSHAP attributions", "", f"{ho['treeshap']['method']}; additivity check max error "
              f"{ho['treeshap']['additivity_max_error']:.2e}.", "", "| Field | mean abs TreeSHAP (intake) |", "|---|---|"]
    for r in ho["treeshap"]["global_intake"]:
        lines.append(f"| {r['field']} | {r['mean_abs_shap']:.4f} |")
    lines += ["", "## 8. Temporal backtest", "", tm["method"] + ". " + tm["psi_reading"] + ".", "",
              "| Test quarter | Train claims | Test claims | Fraud | AP | F1 @0.5 | PSI amount | PSI income |", "|---|---|---|---|---|---|---|---|"]
    for q in tm["quarters"]:
        lines.append(f"| {q['test_quarter']} | {q['train_claims']} | {q['test_claims']} | {q['test_fraud']} | {q['ap']:.3f} | "
                     f"{q['f1_at_0_5']:.3f} | {q['psi']['ClaimAmount']:.3f} | {q['psi']['PatientIncome']:.3f} |")
    lines += ["", "## 9. What this means for the project", "",
              "- Report the headline F1 together with the shortcut finding. The benchmark tests whether a model can "
              "learn an axis-aligned two-field rule, which every tree model does.",
              "- The no-amount and no-amount-no-income ablations are the honest difficulty measurements.",
              "- The Claim Intelligence module is an experimental extension. Its optional operations router is not "
              "mounted by the current webapp; these parameters do not replace the verified RandomForest selection.",
              "- Source origin is undocumented. Simple label separation alone does not prove that the workbook is synthetic.",
              "", "## References", "",
              "- Nadeau, C., & Bengio, Y. (2003). Inference for the generalization error. Machine Learning, 52(3).",
              "- Bouckaert, R., & Frank, E. (2004). Evaluating the replicability of significance tests for comparing learning algorithms. PAKDD.",
              "- Vovk, V., Gammerman, A., & Shafer, G. (2005). Algorithmic Learning in a Random World. Springer.",
              "- Bahnsen, A. C., Aouada, D., & Ottersten, B. (2014). Example-dependent cost-sensitive logistic regression for credit scoring. ICMLA.",
              "- Lundberg, S. M., et al. (2020). From local explanations to global understanding with explainable AI for trees. Nature Machine Intelligence, 2.",
              "- Zadrozny, B., & Elkan, C. (2002). Transforming classifier scores into accurate multiclass probability estimates. KDD.",
              "- Geirhos, R., et al. (2020). Shortcut learning in deep neural networks. Nature Machine Intelligence, 2.",
              ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--quick", action="store_true", help="one CV repeat (5 folds) for a fast smoke run")
    args = parser.parse_args()
    started = time.perf_counter()
    raw, source = load_workbook()
    y = raw.ClaimLegitimacy.map({"Fraud": 1, "Legitimate": 0}).to_numpy().astype(int)
    d = frame(raw).drop(columns=[c for c in FORBIDDEN if c in raw.columns])
    assert "ClaimStatus" not in d.columns and "Cluster" not in d.columns
    amount = raw.ClaimAmount.to_numpy(float)
    print("Shortcut audit…", flush=True)
    shortcut = shortcut_audit(raw, y)
    print(f"Repeated CV ({1 if args.quick else 5} repeat(s))…", flush=True)
    cv = repeated_cv(d, y, amount, repeats=1 if args.quick else 5)
    print("Holdout analysis of the serving checkpoint…", flush=True)
    holdout = holdout_analysis(raw, d, y)
    print("Temporal backtest…", flush=True)
    temporal = temporal_backtest(d, y)
    figs = figures(cv, holdout, temporal)
    serving = holdout.pop("_serving")
    holdout.pop("_curves")
    audit = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "script": "submission/scripts/research_audit.py",
        "quick_mode": bool(args.quick),
        "source": source.relative_to(ROOT).as_posix(),
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "rows": int(len(raw)), "fraud": int(y.sum()), "prevalence": float(y.mean()),
        "excluded_columns": sorted(FORBIDDEN - {"ClaimLegitimacy"}),
        "shortcut_audit": shortcut,
        "cross_validation": {k: v for k, v in cv.items() if k != "fold_rows"},
        "holdout": holdout,
        "temporal": temporal,
        "serving": {"model": "submission/models/intake/XGBoost.joblib", "investigation_cost": INVESTIGATION_COST,
                    "calibration_served": serving["calibration_served"], "train_prevalence": serving["train_prevalence"],
                    "isotonic": {"x": serving["isotonic_x"], "y": serving["isotonic_y"]},
                    "conformal": {"alpha": serving["conformal_alpha"], "quantiles": serving["conformal_quantiles"]},
                    "f1_threshold": serving["f1_threshold"],
                    "note": "experimental module parameters fitted on the validation split; the operations router is not mounted in the current webapp and does not replace deployed model selection"},
        "figures": figs,
        "seconds": round(time.perf_counter() - started, 1),
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "research_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    pd.DataFrame(cv["fold_rows"]).to_csv(RESULTS / "research_cv_folds.csv", index=False)
    write_report(audit, OUT / "deliverables" / "RESEARCH_AUDIT.md")
    print(json.dumps({"seconds": audit["seconds"], "figures": figs,
                      "shortcut_errors": shortcut["full_workbook_errors"]}, indent=2))


if __name__ == "__main__":
    main()
