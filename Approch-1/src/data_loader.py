"""
Data loading and integrity verification module for Approach 1.
"""
import hashlib
from typing import Dict, Any, Tuple
import pandas as pd
from .config import RAW_DATA_PATH, TARGET_COLUMN

def compute_file_hash(path) -> str:
    """Computes SHA-256 hash of a file."""
    hasher = hashlib.sha256()
    with open(path, 'rb') as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()

def load_raw_dataset(path=None) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Loads raw Excel workbook and performs a rigorous data integrity audit.
    """
    data_path = path or RAW_DATA_PATH
    if not data_path.exists():
        raise FileNotFoundError(f"Raw dataset not found at {data_path}")

    sha256_hash = compute_file_hash(data_path)
    df = pd.read_excel(data_path)

    # Dataset audit
    total_rows = len(df)
    total_cols = len(df.columns)
    missing_cells = int(df.isna().sum().sum())
    duplicate_rows = int(df.duplicated().sum())

    target_counts = df[TARGET_COLUMN].value_counts().to_dict()
    fraud_count = int(target_counts.get('Fraud', 0))
    legit_count = int(target_counts.get('Legitimate', 0))
    fraud_prevalence = (fraud_count / total_rows) * 100 if total_rows > 0 else 0.0

    audit_meta = {
        'source_path': str(data_path),
        'sha256': sha256_hash,
        'total_rows': total_rows,
        'total_columns': total_cols,
        'missing_cells': missing_cells,
        'duplicate_rows': duplicate_rows,
        'fraud_count': fraud_count,
        'legitimate_count': legit_count,
        'fraud_prevalence_pct': round(fraud_prevalence, 2),
        'date_min': str(df['ClaimDate'].min()) if 'ClaimDate' in df.columns else None,
        'date_max': str(df['ClaimDate'].max()) if 'ClaimDate' in df.columns else None,
    }

    return df, audit_meta

if __name__ == "__main__":
    df, meta = load_raw_dataset()
    print("Dataset audit completed:")
    for k, v in meta.items():
        print(f"  {k}: {v}")
