"""
Data Preprocessing, Feature Engineering, and Leakage-Controlled Pipeline.
========================================================================
Maintains the strict 29-feature tabular contract across Approach 1.
Implements standardized scaling for numeric continuous features, one-hot
encoding for categorical attributes, temporal decomposition of claim dates,
and stringent target leakage prevention.

Mathematical Foundations & Preprocessing Theory:
------------------------------------------------
1. Standard Normalization (Z-Score Scaling):
   For each numerical feature j in {ClaimAmount, PatientAge, PatientIncome, ...}:
       z_{ij} = ( x_{ij} - mu_j ) / sigma_j
   where sample mean mu_j and standard deviation sigma_j are computed strictly on the
   training partition D_train to prevent data snooping:
       mu_j = (1/N_train) * sum_{i in D_train} x_{ij}
       sigma_j = sqrt( (1 / (N_train - 1)) * sum_{i in D_train} (x_{ij} - mu_j)^2 )

2. One-Hot Dummy Encoding (Categorical Attributes):
   Categorical variables C_k with cardinality |C_k| are projected into binary indicator vectors:
       e_{ik} = [ I(c_i = v_1), I(c_i = v_2), ..., I(c_i = v_{|C_k|}) ]
   Across the 6 categorical features (Gender, Specialty, MaritalStatus, EmploymentStatus,
   ClaimType, SubmissionMethod), 22 orthogonal binary indicator columns are generated.

3. Total Feature Space Contract (D = 29 dimensions):
   - 7 Continuous / Discrete Numeric Features (Z-Score Standardized):
     [ClaimAmount, PatientAge, PatientIncome, ClaimYear, ClaimMonth, ClaimDayOfWeek, Cluster]
   - 22 One-Hot Binary Dummy Indicators.
   Total Dimensionality = 7 + 22 = 29 features.

4. Target Leakage Prevention:
   A critical vulnerability in claims analysis is the presence of 'ClaimStatus'
   (Approved / Denied / Pending). In real-world insurance ecosystems, ClaimStatus is a
   post-adjudication outcome assigned *after* claims review. Including ClaimStatus introduces
   severe target leakage, producing artificially perfect accuracy that collapses in production.
   This preprocessor rigorously enforces the removal of ClaimStatus prior to model training.

Authors:
  - J. Ganesh (23BDS024)
  - B. Varshith (23BDS011)
  - M. Jagadeshwar (23BDS033)
Faculty Adviser:
  - Prof. Ramesh Athe (ramesh@iiitdwd.ac.in)
Institution:
  - Indian Institute of Information Technology (IIIT) Dharwad
"""

from typing import Dict, Any, Tuple, Optional, List
import os
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .config import (
    DROP_COLUMNS,
    LEAKY_COLUMNS,
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
    TARGET_COLUMN,
    TARGET_MAP,
    PROCESSED_DATA_DIR,
    RANDOM_STATE,
    CATEGORICAL_CATEGORIES,
)
from .data_loader import load_raw_dataset
from .logger import get_logger

# Module-level structured logger
logger = get_logger("approach1.preprocessor")


def build_date_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Decomposes ClaimDate into temporal features: Year, Month, and DayOfWeek.

    Parameters:
        df: Input DataFrame containing 'ClaimDate' column.

    Returns:
        DataFrame augmented with 'ClaimYear', 'ClaimMonth', and 'ClaimDayOfWeek'.
    """
    d = df.copy()
    if 'ClaimDate' in d.columns:
        dates = pd.to_datetime(d['ClaimDate'], errors='coerce')
        d['ClaimYear'] = dates.dt.year.fillna(2023).astype(int)
        d['ClaimMonth'] = dates.dt.month.fillna(1).astype(int)
        d['ClaimDayOfWeek'] = dates.dt.dayofweek.fillna(0).astype(int)
        logger.debug(f"Extracted temporal features from ClaimDate: Year, Month, DayOfWeek")
    return d


def clean_and_prepare_features(df: pd.DataFrame, drop_target: bool = True) -> Tuple[pd.DataFrame, Optional[pd.Series]]:
    """
    Cleans raw DataFrame, strips identifiers, high-cardinality codes, and leakage fields.

    Parameters:
        df: Raw input DataFrame.
        drop_target: If True, separates and drops TARGET_COLUMN from feature set.

    Returns:
        Tuple of (clean_feature_df, target_series_or_None).
    """
    d = build_date_features(df)

    # 1. Encode binary target if present
    y = None
    if TARGET_COLUMN in d.columns:
        y = d[TARGET_COLUMN].map(TARGET_MAP)
        if drop_target:
            d = d.drop(columns=[TARGET_COLUMN])
        logger.debug(f"Mapped target column '{TARGET_COLUMN}' using mapping: {TARGET_MAP}")

    # 2. Drop high-cardinality codes and identifiers
    cols_to_drop = [c for c in DROP_COLUMNS if c in d.columns]
    if cols_to_drop:
        d = d.drop(columns=cols_to_drop)
        logger.debug(f"Dropped identifier / high-cardinality columns: {cols_to_drop}")

    # 3. LEAKAGE GUARD: Eliminate post-adjudication decision fields
    leaky_to_drop = [c for c in LEAKY_COLUMNS if c in d.columns]
    if leaky_to_drop:
        d = d.drop(columns=leaky_to_drop)
        logger.info(f"[LEAKAGE GUARD] Successfully eliminated post-adjudication columns: {leaky_to_drop}")

    return d, y


def create_preprocessor() -> ColumnTransformer:
    """
    Instantiates scikit-learn ColumnTransformer configured with:
      - StandardScaler on NUMERIC_FEATURES (7 continuous variables)
      - OneHotEncoder on CATEGORICAL_FEATURES (6 nominal variables, yielding 22 columns)

    Returns:
        Configured ColumnTransformer instance.
    """
    preprocessor = ColumnTransformer(
        transformers=[
            ('num', StandardScaler(), NUMERIC_FEATURES),
            ('cat', OneHotEncoder(categories=[CATEGORICAL_CATEGORIES[c] for c in CATEGORICAL_FEATURES],
                                  handle_unknown='ignore', sparse_output=False), CATEGORICAL_FEATURES)
        ]
    )
    logger.debug(
        f"Configured ColumnTransformer: {len(NUMERIC_FEATURES)} numeric features, "
        f"{len(CATEGORICAL_FEATURES)} categorical features"
    )
    return preprocessor


def run_preprocessing_pipeline(
    output_dir: Optional[str] = None,
    save_artifacts: bool = True
) -> Dict[str, Any]:
    """
    Executes end-to-end preprocessing pipeline:
    1. Loads raw dataset and audits integrity.
    2. Extracts date features and excludes leakage columns.
    3. Performs stratified 70/15/15 split.
    4. Fits ColumnTransformer on training partition only (preventing test set contamination).
    5. Transforms train, val, and test splits into 29-feature matrices.
    6. Saves preprocessor.joblib, feature_names.txt, CSVs, and NPY files.

    Returns:
        Dictionary of summary metadata, feature names, fitted preprocessor, and arrays.
    """
    out_dir = output_dir or PROCESSED_DATA_DIR
    os.makedirs(out_dir, exist_ok=True)

    logger.info("Starting Approach 1 Data Preprocessing Pipeline...")

    # Step 1: Load raw dataset
    raw_df, audit_meta = load_raw_dataset()
    logger.info(f"Loaded raw dataset with shape {raw_df.shape} | Missing values: {audit_meta.get('missing_total', 0)}")

    # Step 2: Clean features and prune leakage fields
    X_df, y_series = clean_and_prepare_features(raw_df, drop_target=True)
    logger.info(f"Cleaned feature DataFrame shape: {X_df.shape} (Leakage columns stripped)")

    # Step 3: Stratified 70/15/15 Split
    # Split 1: 70% Train, 30% Temp
    X_train, X_temp, y_train, y_temp = train_test_split(
        X_df, y_series, test_size=0.30, random_state=RANDOM_STATE, stratify=y_series
    )
    # Split 2: 15% Validation, 15% Test
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.50, random_state=RANDOM_STATE, stratify=y_temp
    )

    logger.info(
        f"Partitioned dataset into stratified cohorts: "
        f"Train={len(X_train)} (Fraud={int(y_train.sum())}, {y_train.mean()*100:.2f}%), "
        f"Val={len(X_val)} (Fraud={int(y_val.sum())}, {y_val.mean()*100:.2f}%), "
        f"Test={len(X_test)} (Fraud={int(y_test.sum())}, {y_test.mean()*100:.2f}%)"
    )

    # Step 4: Fit preprocessor on training data ONLY
    preprocessor = create_preprocessor()
    X_train_proc = preprocessor.fit_transform(X_train)
    X_val_proc = preprocessor.transform(X_val)
    X_test_proc = preprocessor.transform(X_test)

    # Step 5: Extract exact feature names
    cat_feature_names = list(
        preprocessor.named_transformers_['cat'].get_feature_names_out(CATEGORICAL_FEATURES)
    )
    feature_names = NUMERIC_FEATURES + cat_feature_names

    logger.info(f"Feature transformation complete: Output matrix D={len(feature_names)} columns (7 numeric + 22 one-hot)")

    # Step 6: Save artifacts if requested
    if save_artifacts:
        # Save raw-level split CSVs
        X_train.to_csv(os.path.join(out_dir, 'X_train.csv'), index=False)
        y_train.to_csv(os.path.join(out_dir, 'y_train.csv'), index=False)
        X_val.to_csv(os.path.join(out_dir, 'X_val.csv'), index=False)
        y_val.to_csv(os.path.join(out_dir, 'y_val.csv'), index=False)
        X_test.to_csv(os.path.join(out_dir, 'X_test.csv'), index=False)
        y_test.to_csv(os.path.join(out_dir, 'y_test.csv'), index=False)

        # Save processed numpy arrays
        np.save(os.path.join(out_dir, 'X_train.npy'), X_train_proc.astype(np.float32))
        np.save(os.path.join(out_dir, 'y_train.npy'), y_train.values.astype(np.int32))
        np.save(os.path.join(out_dir, 'X_val.npy'), X_val_proc.astype(np.float32))
        np.save(os.path.join(out_dir, 'y_val.npy'), y_val.values.astype(np.int32))
        np.save(os.path.join(out_dir, 'X_test.npy'), X_test_proc.astype(np.float32))
        np.save(os.path.join(out_dir, 'y_test.npy'), y_test.values.astype(np.int32))

        # Save fitted transformer and feature names list
        joblib.dump(preprocessor, os.path.join(out_dir, 'preprocessor.joblib'))
        with open(os.path.join(out_dir, 'feature_names.txt'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(feature_names))

        logger.info(f"Persisted preprocessor artifacts and numpy splits to {out_dir}")

    return {
        'audit': audit_meta,
        'feature_names': feature_names,
        'preprocessor': preprocessor,
        'shapes': {
            'train': X_train_proc.shape,
            'val': X_val_proc.shape,
            'test': X_test_proc.shape
        },
        'fraud_counts': {
            'train': int(y_train.sum()),
            'val': int(y_val.sum()),
            'test': int(y_test.sum())
        },
        'arrays': {
            'X_train': X_train_proc, 'y_train': y_train.values,
            'X_val': X_val_proc, 'y_val': y_val.values,
            'X_test': X_test_proc, 'y_test': y_test.values
        }
    }


def transform_single_claim(claim_dict: Dict[str, Any], preprocessor=None) -> np.ndarray:
    """
    Transforms a single claim dictionary into a 29-feature vector for inference.
    Handles date derivation and missing fields robustly.

    Parameters:
        claim_dict: Dictionary containing raw claim key-value pairs.
        preprocessor: Optional pre-loaded ColumnTransformer.

    Returns:
        Numpy array of shape (1, 29) with float32 values.
    """
    if preprocessor is None:
        prep_path = os.path.join(PROCESSED_DATA_DIR, 'preprocessor.joblib')
        preprocessor = joblib.load(prep_path)

    df_row = pd.DataFrame([claim_dict])
    df_clean, _ = clean_and_prepare_features(df_row, drop_target=False)

    # Ensure all required numeric and categorical columns exist with defaults
    for col in NUMERIC_FEATURES:
        if col not in df_clean.columns:
            df_clean[col] = 0.0
    for col in CATEGORICAL_FEATURES:
        if col not in df_clean.columns:
            df_clean[col] = 'Unknown'

    # Reorder columns to match preprocessing order
    df_clean = df_clean[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
    feature_vector = preprocessor.transform(df_clean)
    return feature_vector.astype(np.float32)


def transform_batch_claims(claims_list: List[Dict[str, Any]], preprocessor=None) -> np.ndarray:
    """
    Vectorized transformation of multiple claim dictionaries into a (N, 29) feature matrix.
    High-throughput batch inference pipeline for production claim triage.

    Parameters:
        claims_list: List of dictionaries containing raw claim key-value pairs.
        preprocessor: Optional pre-loaded ColumnTransformer.

    Returns:
        Numpy array of shape (N, 29) with float32 values.
    """
    if preprocessor is None:
        prep_path = os.path.join(PROCESSED_DATA_DIR, 'preprocessor.joblib')
        preprocessor = joblib.load(prep_path)

    if not claims_list:
        return np.empty((0, 29), dtype=np.float32)

    df_raw = pd.DataFrame(claims_list)
    df_clean, _ = clean_and_prepare_features(df_raw, drop_target=False)

    for col in NUMERIC_FEATURES:
        if col not in df_clean.columns:
            df_clean[col] = 0.0
        else:
            df_clean[col] = pd.to_numeric(df_clean[col], errors='coerce').fillna(0.0)

    for col in CATEGORICAL_FEATURES:
        if col not in df_clean.columns:
            df_clean[col] = 'Unknown'
        else:
            df_clean[col] = df_clean[col].fillna('Unknown').astype(str)

    df_clean = df_clean[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
    feature_matrix = preprocessor.transform(df_clean)
    return feature_matrix.astype(np.float32)


if __name__ == "__main__":
    result = run_preprocessing_pipeline()
    print("Preprocessing completed successfully.")
    print("Feature dimensions:", result['shapes'])
    print("Fraud distribution:", result['fraud_counts'])
    print("Features count:", len(result['feature_names']))
