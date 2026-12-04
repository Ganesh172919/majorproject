"""Build and verify the portable submission archive for all four approaches."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
from submission_policy import private_reason, secret_findings

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "submission"
COMPONENTS = ("Approch-1", "Approch-2-DL", "Approach-3-Agentic-AI", "frontend",
              "backend", "ml-service", "submission", "docs", "documentation", "scripts", "tests")
ROOT_FILES = {"README.md", "AGENTS.md", "SUBMISSION_VERIFICATION_REPORT.md", ".gitignore", ".gitattributes",
              ".env.example",
              "Medical_Insurance_Claim_Fraud_Detection_Project_Statement.pdf",
              "CHANGELOG.md", "CODE_OF_CONDUCT.md", "CONTRIBUTING.md", "SECURITY.md", "SUPPORT.md",
              "TEST_INFRA.md", "TEST_READY.md", "llms.txt"}
SKIP_DIRS = {".build", ".git", ".venv", "venv", "node_modules", "__pycache__", "backups",
             ".pytest_cache", ".ipynb_checkpoints", "logs"}
SKIP_SUFFIXES = {".pyc", ".tmp", ".log", ".db", ".sqlite", ".sqlite3", ".db-wal", ".db-shm"}


def include(path: Path, archive: Path, manifest: Path) -> bool:
    """Keep source and evidence while excluding local accounts and credentials."""
    relative = path.relative_to(ROOT)
    baseline_doc = relative.parts[0] == 'documentation' and path.suffix.lower() == '.md'
    if private_reason(relative.as_posix()):
        return False
    if not path.is_file() or path.is_symlink() or (not baseline_doc and any(part in SKIP_DIRS for part in relative.parts)):
        return False
    if path in (archive, manifest) or path.suffix.lower() in SKIP_SUFFIXES:
        return False
    # Receipts identify the finished ZIP and must remain outside it to avoid a
    # checksum that changes itself on every rebuild.
    if relative.as_posix() in {'submission/results/release_checksum.json',
                               'submission/results/portable_package_check.json'}:
        return False
    if path.suffix.lower() == '.zip' and path.name != 'Mini_Project_Report_LaTeX.zip':
        return False
    if path.name.startswith(".env") and path.name != ".env.example":
        return False
    if relative.as_posix() == "submission/deliverables/Presentation.pptx" or relative.parts[:4] == (
        "submission", "deliverables", "previews", "presentation"
    ):
        return False
    if "claims_decision.db" in path.name or (not baseline_doc and "dossiers" in relative.parts):
        return False
    return not (relative.parts[0] in ("frontend", "backend") and "dist" in relative.parts)


def main() -> None:
    archive = OUT / "deliverables" / "Submission_Package.zip"
    manifest_path = OUT / "results" / "package_manifest.json"
    e2e=json.loads((ROOT/'tests/e2e/test_results.json').read_text(encoding='utf-8'))
    if (e2e.get('overall_status')!='PASS' or e2e.get('total_failed') or e2e.get('total_skipped')
            or e2e.get('total_executed',0)!=e2e.get('total_passed') or not e2e.get('total_executed')):
        raise ValueError('Full end-to-end verification must pass before packaging')
    for name,expected in [('research_verification.json','passed'),('modern_baseline.json','completed'),
                          ('modern_verification.json','passed'),('document_verification.json','passed'),
                          ('report_presentation_verification.json','passed'),
                          ('research_supplement_verification.json','passed'),
                          ('security_audit.json','passed')]:
        report=json.loads((OUT/'results'/name).read_text(encoding='utf-8'))
        if report.get('status')!=expected:
            raise ValueError(f'Required verification is not successful: {name}')
    modern=json.loads((OUT/'results/modern_verification.json').read_text(encoding='utf-8'))
    supplement=json.loads((OUT/'results/research_supplement_verification.json').read_text(encoding='utf-8'))
    for name,sha in supplement['evidence'].items():
        if sha!=hashlib.sha256((OUT/'results'/name).read_bytes()).hexdigest():
            raise ValueError('Supplementary research evidence changed since verification: '+name)
    if supplement['code_sha256']!=hashlib.sha256((OUT/'scripts/research_audit.py').read_bytes()).hexdigest():
        raise ValueError('Supplementary research code changed since verification')
    if modern['result_sha256']!=hashlib.sha256((OUT/'results/modern_baseline.json').read_bytes()).hexdigest():
        raise ValueError('Modern results have changed since verification')
    modern_results=json.loads((OUT/'results/modern_baseline.json').read_text(encoding='utf-8'))
    for record in modern_results['checkpoints']:
        path=(ROOT/record['path']).resolve()
        if not path.is_relative_to(ROOT) or hashlib.sha256(path.read_bytes()).hexdigest()!=record['sha256']:
            raise ValueError('Modern checkpoint has changed since verification')
    research=json.loads((OUT/'results/research_verification.json').read_text(encoding='utf-8'))
    for record in research['checkpoints']:
        suffix='.pt' if record['model'] in ['MLP','ResidualMLP','CNN1D'] else '.joblib'
        path=OUT/'models'/record['scenario']/(record['model']+suffix)
        if hashlib.sha256(path.read_bytes()).hexdigest()!=record['sha256']:
            raise ValueError('Shared checkpoint has changed since verification')
    document=json.loads((OUT/'results/document_verification.json').read_text(encoding='utf-8'))
    for name,record in document['files'].items():
        if record['sha256']!=hashlib.sha256((ROOT/name).read_bytes()).hexdigest():
            raise ValueError('Document has changed since verification: '+name)
    presentation=json.loads((OUT/'results/report_presentation_verification.json').read_text(encoding='utf-8'))
    if not presentation.get('all_pages_and_slides_visually_reviewed'):
        raise ValueError('Current report and defense must be visually reviewed')
    for name,record in presentation['files'].items():
        if record['sha256']!=hashlib.sha256((ROOT/name).read_bytes()).hexdigest():
            raise ValueError('Report, defense or preview changed since review: '+name)
    for name,sha in presentation['evidence'].items():
        if sha!=hashlib.sha256((OUT/'results'/name).read_bytes()).hexdigest():
            raise ValueError('Report/defense evidence changed since review: '+name)
    capacity=json.loads((OUT/'results/capacity_final.json').read_text(encoding='utf-8'))
    consolidated=json.loads((OUT/'results/work_order_verification.json').read_text())
    if consolidated['status']!='verified_with_limitations' or any(r['failed'] for r in consolidated['checks'].values()):
        raise ValueError('Current consolidated functional checks must pass')
    for name,digest in consolidated['evidence_sha256'].items():
        path=(ROOT/name).resolve()
        if not path.is_relative_to(ROOT) or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError('Consolidated verification evidence changed: '+name)
    ai=json.loads((OUT/'results/ai_functionality_check.json').read_text())
    if ai['status']!='passed' or ai['checkpoint_score_comparisons']!=792:
        raise ValueError('Independent authenticated AI parity must pass')
    for name,digest in {**ai['runtime_source_sha256'],**ai['artifact_sha256'],**ai['verifier_sha256']}.items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('AI source/artifact differs from verified runtime: '+name)
    if document.get('ai_functionality_sha256')!=hashlib.sha256((OUT/'results/ai_functionality_check.json').read_bytes()).hexdigest():
        raise ValueError('Paper review must bind current independent AI functionality evidence')
    intelligence_path=OUT/'results/claim_intelligence_check.json'
    major_path=OUT/'results/major_agent_evaluation.json'
    publication_path=OUT/'results/publication_study.json'
    publication=json.loads(publication_path.read_text());publication_sha=hashlib.sha256(publication_path.read_bytes()).hexdigest()
    publication_check=json.loads((OUT/'results/publication_study_verification.json').read_text())
    if publication_check['status']!='passed' or publication_check['result_sha256']!=publication_sha:
        raise ValueError('Checked publication study required')
    if publication_check['verifier_sha256']!=hashlib.sha256((ROOT/'scripts/verify/verify_publication_study.py').read_bytes()).hexdigest():raise ValueError('Publication verifier changed')
    for name,digest in {**publication['source_sha256'],**publication['input_sha256']}.items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:raise ValueError('Publication source/input changed: '+name)
    if (ROOT/'frontend/public/data/publication-study.json').read_bytes()!=publication_path.read_bytes():raise ValueError('Website publication evidence differs')
    pb=json.loads((OUT/'results/publication_browser_check.json').read_text())
    if pb['status']!='passed' or len(pb['checks'])!=4 or pb['page_errors'] or pb['study_sha256']!=publication_sha:raise ValueError('Fresh publication browser checks required')
    if document.get('publication_study_sha256')!=publication_sha or presentation.get('publication_study_sha256')!=publication_sha:raise ValueError('Documents must bind publication study')
    major=json.loads(major_path.read_text())
    if major['status']!='passed' or major['cohort']['cases']!=675 or major['cohort']['counterfactual_rechecks_verified']!=275:
        raise ValueError('Major-agent evidence must pass')
    for name,digest in major['source_sha256'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:raise ValueError('Major-agent source differs: '+name)
    for name,relative in [('XGBoost.joblib','submission/models/intake/XGBoost.joblib'),('preprocessor.joblib','submission/models/intake/preprocessor.joblib'),('audit','submission/results/research_audit.json')]:
        if hashlib.sha256((ROOT/relative).read_bytes()).hexdigest()!=major['artifact_sha256'][name]:raise ValueError('Major-agent artifact differs: '+relative)
    if (ROOT/'frontend/public/data/major-agent-evaluation.json').read_bytes()!=major_path.read_bytes():raise ValueError('Website major study differs')
    if document.get('major_agent_sha256')!=hashlib.sha256(major_path.read_bytes()).hexdigest():raise ValueError('Paper must bind major study')
    intelligence=json.loads(intelligence_path.read_text())
    if intelligence['status']!='passed' or document.get('claim_intelligence_sha256')!=hashlib.sha256(intelligence_path.read_bytes()).hexdigest():
        raise ValueError('Current intake intelligence evidence must be bound in paper review')
    for name,digest in intelligence['evidence_sha256'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Intake intelligence source/artifact changed: '+name)
    website=json.loads((OUT/'results/website_functional_check.json').read_text())
    actual_frontend={p.relative_to(ROOT).as_posix() for p in (ROOT/'frontend/src').rglob('*') if p.is_file()}
    if set(website['source_sha256'])!=actual_frontend:
        raise ValueError('Frontend source inventory differs from browser verification')
    for name,digest in website['source_sha256'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Frontend changed after browser verification: '+name)
    if capacity.get('status')!='verified_with_limitations' or not capacity['load']['all_measured_hold_targets_passed']:
        raise ValueError('Completed final capacity evidence is required; proposed misses must remain disclosed')
    if consolidated.get('measured_target_outcomes')!=capacity.get('target_outcomes') or capacity['target_outcomes']['production_ready'] is not False:
        raise ValueError('Consolidated evidence must preserve measured target outcomes and research-only readiness')
    india_path=ROOT/'Approch-1/research/india_v1/results/research.json'
    india_check=json.loads((india_path.parent/'verification.json').read_text())
    if india_check.get('status')!='passed' or india_check['research_sha256']!=hashlib.sha256(india_path.read_bytes()).hexdigest():
        raise ValueError('Offline India research changed after score verification')
    if document.get('india_research_sha256')!=india_check['research_sha256'] or document.get('capacity_sha256')!=hashlib.sha256((OUT/'results/capacity_final.json').read_bytes()).hexdigest():
        raise ValueError('Paper review does not bind current India/capacity evidence')
    public_path=india_path.parent/'public_sensitivity.json'
    public_check=json.loads((india_path.parent/'public_sensitivity_verification.json').read_text())
    public_sha=hashlib.sha256(public_path.read_bytes()).hexdigest()
    if public_check['status']!='passed' or public_check['result_sha256']!=public_sha or document.get('public_sensitivity_sha256')!=public_sha:
        raise ValueError('Paper review must bind independently replayed public-source sensitivity')
    if presentation.get('public_sensitivity_sha256')!=public_sha:
        raise ValueError('Report and defense review must bind current public-source sensitivity')
    public=json.loads(public_path.read_text())
    snapshot=ROOT/'Approch-1/research/india_v1/public_sources/public_evidence.json'
    if public['public_snapshot_sha256']!=hashlib.sha256(snapshot.read_bytes()).hexdigest():
        raise ValueError('Public-source snapshot changed since sensitivity replay')
    if (ROOT/'frontend/public/data/public_sensitivity.json').read_bytes()!=public_path.read_bytes() or (ROOT/'frontend/public/data/public_evidence.json').read_bytes()!=snapshot.read_bytes():
        raise ValueError('Website public evidence differs from reviewed research')
    tls=OUT/'results/tls_transport_check.json'
    transport=json.loads(tls.read_text())
    if (transport['status']!='passed' or len(transport['checks'])!=8 or not all(c['passed'] for c in transport['checks'])
            or document.get('tls_transport_sha256')!=hashlib.sha256(tls.read_bytes()).hexdigest()):
        raise ValueError('Paper review must bind the eight verified loopback HTTPS checks')
    for name,digest in transport['runtime_source_sha256'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('TLS runtime source changed since verification: '+name)
    if hashlib.sha256((ROOT/'scripts/verify/verify_platform_tls.py').read_bytes()).hexdigest()!=transport['verifier_sha256']:
        raise ValueError('TLS verifier changed since its live run')
    files = [path for name in COMPONENTS for path in (ROOT / name).rglob("*")
             if include(path, archive, manifest_path)]
    files.extend(path for path in ROOT.iterdir() if path.name in ROOT_FILES
                 and include(path, archive, manifest_path))
    files = sorted(set(files))
    findings = []
    for path in files:
        findings.extend(secret_findings(path.relative_to(ROOT).as_posix(), path.read_bytes()))
    if findings:
        raise ValueError('Release privacy scan failed (values redacted): ' + json.dumps(findings))
    records = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest()} for path in files]
    required = {
        "Approch-1/webapp/app.py", "Approch-1/src/decision_model.py", "Approch-1/src/agentic_engine.py",
        "Approch-1/data/processed/preprocessor.joblib", "Approach-3-Agentic-AI/app/main.py",
        "frontend/package-lock.json", "backend/node-api/package-lock.json", "ml-service/app/main.py",
        "submission/START_DEMO.ps1", "submission/SUBMISSION_GUIDE.md",
        "submission/DOCUMENTATION_PROMPT.txt", "submission/results/research_verification.json",
        "submission/results/modern_baseline.json", "submission/results/modern_verification.json",
        "submission/results/modern_protocol.json", "Approch-2-DL/requirements-modern.txt",
        "submission/results/report_presentation_verification.json",
        "submission/results/research_supplement_verification.json",
        "submission/results/research_audit.json", "submission/results/research_cv_folds.csv",
        "submission/scripts/research_audit.py", "submission/scripts/verify_research_supplement.py",
        "submission/scripts/verify_report_presentation.py",
        "Approch-2-DL/scripts/train_modern_baseline.py", "Approch-2-DL/scripts/modern_tabm.py",
        "Approch-1/evaluation/live_system_validation.json", "Approch-1/evaluation/browser_validation.json",
        "submission/deliverables/Defense_Presentation.pptx", "submission/deliverables/IEEE_RESEARCH_PAPER.pdf",
        "submission/deliverables/Project_Report.docx", "submission/deliverables/PROJECT_REPORT.pdf",
        "Approch-1/webapp/library.py", "Approch-1/webapp/templates/workspaces.html",
        "Approch-1/webapp/static/workspaces.js", "Approch-1/webapp/static/workspaces.css",
        "submission/deliverables/IMPROVEMENTS.md",
        "submission/deliverables/MINI_PROJECT_REPORT.pdf",
        "submission/deliverables/Mini_Project_Report_LaTeX.zip",
        "submission/deliverables/previews/defense/manifest.json", "Approch-1/src/structured_decisions.py",
        "Approch-1/evaluation/workbook_replay.json", "Approch-1/scripts/backup_ledger.py",
    }
    required.update(f"Approch-1/models/{name}.joblib" for name in
                    ("LogisticRegression", "RandomForest", "XGBoost", "SVM", "GradientBoosting", "DenseMLP"))
    required.update(f"Approch-2-DL/models/{name}/{name}_best.pt" for name in
                    ("mlp", "residualmlp", "cnn1d", "tabtransformer", "autoencoder"))
    required.update(f"Approch-2-DL/models/modern_tabm/{scenario}/seed_{seed}.pt"
                    for scenario in ['intake','temporal'] for seed in [42,43,44])
    missing = required - {record["path"] for record in records}
    if missing:
        raise FileNotFoundError(f"Missing submission components: {', '.join(sorted(missing))}")
    core_bills = ROOT / "Approch-1" / "database" / "benchmark_bills"
    bill_count = sum(path.parent == core_bills and path.match("BILL-BENCH-*.pdf") for path in files)
    if bill_count != 100:
        raise ValueError(f"Expected 100 core billing PDFs, found {bill_count}")
    manifest = {"file_count": len(records), "core_synthetic_bills": bill_count,
                "release_profile": "shareable-source-and-demo",
                "privacy": "Local secrets, databases, raw claims and row-level derivatives excluded. "
                           "Reproduction requires the authorized source workbook separately.",
                "secret_scan_findings": 0, "files": records}
    temporary = archive.with_suffix(".tmp")
    manifest_bytes = json.dumps(manifest, indent=2).encode("utf-8")
    try:
        with ZipFile(temporary, "w", ZIP_DEFLATED, compresslevel=6) as bundle:
            for path in files:
                bundle.write(path, path.relative_to(ROOT).as_posix())
            bundle.writestr(manifest_path.relative_to(ROOT).as_posix(), manifest_bytes)
        with ZipFile(temporary) as bundle:
            bad = bundle.testzip()
            if bad:
                raise ValueError(f"Invalid compressed entry: {bad}")
            for record in records:
                if private_reason(record['path']):
                    raise ValueError(f"Private archive entry: {record['path']}")
                actual = hashlib.sha256(bundle.read(record["path"])).hexdigest()
                if actual != record["sha256"]:
                    raise ValueError(f"Checksum mismatch: {record['path']}")
        temporary.replace(archive)
        manifest_path.write_bytes(manifest_bytes)
    finally:
        temporary.unlink(missing_ok=True)
    receipt={"archive": archive.relative_to(ROOT).as_posix(), "files": len(records)+1,
             "bytes": archive.stat().st_size,"sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
             "built_at_utc": datetime.now(timezone.utc).isoformat(),"status":"built"}
    (OUT/'results/release_checksum.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(receipt,indent=2))


if __name__ == "__main__":
    main()
