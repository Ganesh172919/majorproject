"""Write a research note from verified aggregate values; no training or downloads."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]


def main():
    research=json.loads((HERE/'results/research.json').read_text())
    verification=json.loads((HERE/'results/verification.json').read_text())
    assert verification['status']=='passed'
    paired=research['paired_training'];cohort=research['synthetic_cohort']['rates']['83.0']
    lines=['---','title: "India-v1 offline paired research"',
        'description: "Measured currency scale invariance, synthetic metadata ablation and synthetic cohort agreement, with external validation limits."',
        'quadrant: record','owner: "@ganesh"','status: verified','last_reviewed: 2026-12-02','---','',
        '# India-v1 offline paired research','',
        'All experiments remain outside the served 29-feature contract. No frozen checkpoint, original bill, '
        'processed partition or source workbook was overwritten. Source-row derivatives and saved probabilities '
        'stay in ignored/release-denied `private/`. The paired-fit stage downloaded no dataset, model weight or additional dependency. '
        'A later owner-authorized public-aggregate retrieval is documented below; it does not supply individual fraud labels.','',
        '## RQ1: Currency scale invariance','',
        'Six models each received three fresh fits: original units, both money columns multiplied by 83 with a '
        'separately fitted training-only scaler, and the synthetic metadata ablation. The canonical factory supplies '
        'identical hyperparameters and training seed 42. Saved random partitions contain 3,150 train, 675 '
        'validation and 675 test rows. Threshold is fixed at 0.5; validation rows are not used to tune this experiment. '
        'Historical test reuse remains explicit. AP is average precision, not trapezoidal PR area.','',
        f"Maximum float64 transformed-feature delta: {paired['maximum_transformed_feature_delta_float64']:.4e}. "
        'All paired float32 matrices are identical. The largest probability delta across all six models is '
        f"{max(row['maximum_probability_delta'] for row in paired['rows']):.4e}. "
        'AP and verdict F1 remain unchanged to numerical precision. This is an empirical unit-handling check, '
        'not a proof of external fraud accuracy or an economically valid currency mapping.','',
        '| Model | Base AP | Scaled AP | Max score delta | Base F1 | India-v1 F1 | India AP delta |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for r in paired['rows']:
        lines.append(f"| {r['model']} | {r['baseline_ap']:.6f} | {r['scaled_ap']:.6f} | {r['maximum_probability_delta']:.3e} | {r['baseline_f1']:.6f} | {r['india_v1_f1']:.6f} | {r['india_v1_ap_delta']:+.6f} |")
    lines += ['', '## RQ3: Agreement on synthetic India cases','',
        'The existing 50 `is_mock_sample=2` cases are scored through both ML compare services '
        'and the standalone Approach 3 chain. They yield twelve verdicts per case, with no cloud calls. '
        'Stored amounts are treated as dataset units, mapped to illustrative INR at 83 and divided by the '
        'sensitivity factor. At 83 this is exactly the original-unit cohort; source currency is unverified.','',
        f"Mean pairwise agreement is {cohort['mean_pairwise_agreement']:.6f}; Fleiss' kappa is "
        f"{cohort['fleiss_kappa']:.6f}. The full pairwise matrix, score quantiles and per-model flag rates are in "
        '`results/research.json`. These are descriptive agreement results, not accuracy estimates. '
        'The later verified public-source PPP sensitivity is described in the follow-up record below.','',
        '## RQ4: Synthetic feature prototype','',
        'Generate claim mode, four policy types, hospital-network status and a state chosen from all 36 codes, '
        'then map state to six zones. Generation is independent of labels. One-hot encoding adds 14 columns '
        'for 43 total. Fit encoders/scalers on training rows only. Metadata augments all 4,500 existing rows '
        'without creating additional independent observations. The same held-out partition and six estimators '
        'supply the paired comparison above.','',
        'The results are mixed. For example, DenseMLP AP increases while its thresholded F1 decreases. '
        'Any movement reflects generator assumptions, finite-sample fitting and this single seed. No lift '
        'demonstrates Indian fraud patterns. The positive allowlist excludes ClaimStatus, labels and IDs. '
        'PIN and raw state never enter the estimator. Tests mutate excluded values and invert labels while '
        'holding the generator seed fixed; permitted features remain identical.','',
        '## RQ2 and real-data access','',
        'The owner subsequently authorized public-source retrieval. PowerShell fetched World Bank WDI, RBI/NSO, '
        'PIB/Health Ministry and Parliament/IRDAI publications; Node normalized 23 attributed observations. '
        'No patient records or fraud labels were generated. The national aggregates cannot identify individual claim '
        'distributions or external fraud accuracy. Repudiated and paid claims are settlement outcomes, never fraud labels. '
        'The 2024 World Bank GDP PPP value is 20.4522424138694, API vintage 2026-11-11. '
        'Rescoring the same 50 existing synthetic cases gives agreement 0.614545 and kappa 0.160067, '
        'with 46/50 amount and 31/50 income values outside training range. Runtime factor remains 83. '
        'See [the verified public-data follow-up](2026-12-public-data-and-website.md), '
        '`results/public_sensitivity.json` and `results/public_sensitivity_verification.json`. '
        'This is a sensitivity analysis, not validation of PPP for medical claims.','',
        '## Reproduction and verification','',
        '```powershell',
        'python -m unittest discover -s Approch-1/research/india_v1 -p test_research.py',
        'python Approch-1/research/india_v1/run_research.py --fixture <private-disposable-manifest>',
        'python Approch-1/research/india_v1/verify_research.py',
        'python Approch-1/research/india_v1/write_note.py',
        '```','',
        'Private source partitions and the owned local verification services are prerequisites. The score verifier '
        f"recomputes {verification['metric_values_recomputed']} AP/F1 values and the cohort agreement independently, "
        'checks input hashes and binds the aggregate result to its code hash. Four research-firewall/trace checks pass. '
        'Fresh-fit metrics are separate from the frozen-checkpoint tables.','',
        'The paired fits emitted non-fatal library OOB/deprecation warnings; no OOB result is used for selection '
        'or reported accuracy. No new foundation model was benchmarked. Current primary-source related work '
        'and an external-validation protocol are in '
        '[the modern-method scope](2026-12-modern-model-scope.md).','']
    (ROOT/'docs/records/evaluations/india-v1-research.md').write_text('\n'.join(lines),encoding='utf-8',newline='\n')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    rows=paired['rows']
    fig,axis=plt.subplots(figsize=(7.6,3.4),layout='constrained')
    axis.barh([r['model'] for r in rows],[r['india_v1_ap_delta'] for r in rows],color='#137c8b')
    axis.axvline(0,color='#555555',linewidth=.8)
    axis.set_xlabel('Average precision difference (synthetic metadata minus paired baseline)')
    axis.set_title('Synthetic India metadata: one seed, historical test reused',fontsize=11)
    for i,row in enumerate(rows):
        value=row['india_v1_ap_delta']
        axis.text(value+(0.0001 if value>=0 else -0.0001),i,f'{value:+.4f}',
            ha='left' if value>=0 else 'right',va='center',fontsize=9)
    axis.set_xlim(-.0065,.0075)
    fig.savefig(HERE/'results/synthetic_metadata_ap.png',dpi=180)
    plt.close(fig)
    print('Wrote verified research note and labelled synthetic comparison figure.')


if __name__=='__main__':main()
