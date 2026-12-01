# Result analysis: Approach 1

Updated: 20 October 2026. Counts below reproduce [result_analysis.txt](../../../../Approch-1/evaluation/result_analysis.txt). Metrics are saved in [model_results.csv](../../../../Approch-1/evaluation/model_results.csv). The complete maintained discussion is in [Results](../documentation/05_results.md).

> [!NOTE]
> **Updated 6-Classifier & Script Sync (Verified 2026-11-11):** The table below preserves the earlier October 20 `result_analysis.txt` snapshot across the 5 classical models (`GradientBoosting` `635/0/1/39`). Canonical metrics in [`model_results.json`](../../../../Approch-1/evaluation/model_results.json) and updated [`scripts/error_analysis.py`](../../../../Approch-1/scripts/error_analysis.py) now evaluate all **6** Approach 1 models including **`DenseMLP`** (`Test_F1 = 0.8916`), with updated held-out test F1 scores of `GradientBoosting 0.9877`, `XGBoost 0.9877`, `RandomForest 0.9873`, `SVM 0.9114`, `DenseMLP 0.8916`, and `LogisticRegression 0.7692`.

Train/validation/test sizes are 3,150 / 675 / 675, with 189 / 41 / 40 fraud cases. Preprocessing is fitted on training only. The 29-column contract excludes `ClaimStatus`. Model selection uses validation F1 and selects GradientBoosting.

| Model | TN | FP | FN | TP |
|---|---:|---:|---:|---:|
| LogisticRegression | 611 | 24 | 0 | 40 |
| RandomForest | 635 | 0 | 1 | 39 |
| XGBoost | 634 | 1 | 0 | 40 |
| SVM | 622 | 13 | 2 | 38 |
| GradientBoosting | 635 | 0 | 1 | 39 |

XGBoost detects all 40 labeled test frauds with one false alarm; LogisticRegression does so with 24 false alarms. RandomForest and GradientBoosting each miss one fraud with no false alarms. SVM misses two frauds and flags 13 legitimate claims.

Near-perfect results on this random split do not establish future performance. The supplied `Cluster` field is strongly associated with fraud, but its generation process is not documented in Approach 1. Audit its provenance, evaluate without it, and validate on later independent claims before operational use. No calibration, business-cost threshold selection, or fairness audit is implemented here.

![Error counts](../../../../Approch-1/evaluation/error_analysis_fp_fn.png)

`error_analysis.py` regenerates `result_analysis.txt` and the figure; this Markdown narrative is maintained separately.
