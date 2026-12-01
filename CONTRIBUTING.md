# Contributing to Health Insurance Fraud Intelligence Platform

Thank you for your interest in contributing to the Health Insurance Fraud Intelligence Platform. This project was developed as part of **IIIT Dharwad B.Tech Mini-Project 2 (Data Science & AI)**.

---

## 1. Code of Conduct

All contributors and participants agree to uphold the standards outlined in [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md). Please report unacceptable behavior to `ramesh@iiitdwd.ac.in`.

---

## 2. Getting Started & Development Setup

1. Review the [Getting Started Tutorial](docs/tutorials/getting-started.md) to set up your local environment.
2. Ensure you have Python 3.10+ and Node.js 18+ installed.
3. Install frontend and gateway dependencies:
   ```bash
   npm --prefix frontend install
   npm --prefix backend/node-api install
   ```
4. Install Python dependencies:
   ```bash
   pip install -r Approch-1/requirements.txt
   pip install -r ml-service/requirements.txt
   pip install -r Approach-3-Agentic-AI/requirements.txt
   ```

---

## 3. Git Workflow & Conventional Commits

- Create feature branches from `main`: `git checkout -b feature/your-feature-name` or `git checkout -b docs/your-docs-update`.
- Use **Conventional Commits**:
  - `feat(scope): add new inference route`
  - `fix(scope): resolve NaN check in Pydantic schema`
  - `docs(scope): document TabTransformer evaluation metrics`
  - `test(scope): add browser test for decision tab`
  - `refactor(scope): streamline XAI waterfall computation`

---

## 4. Verification and Testing

Before submitting a pull request, run the verification suite:

```powershell
# 1. Run the documentation preservation guard
python scripts/docs/check-no-deletions.py

# 2. Run documentation freshness and coverage checks
python scripts/docs/doc-freshness.py
python scripts/docs/check-config-coverage.py

# 3. Run browser automated verification
python Approch-1/scripts/browser_verify_complete_suite.py
```

---

## 5. Non-Negotiable Documentation Rules

When making changes that alter user-visible behavior or API contracts:
- **Rule R1 (Zero Deletions):** Never delete or overwrite existing documentation files. Add new sections or pages.
- **Rule R2 (Grounding):** Every statement, default value, or metric must cite source code in an **Evidence** footer.
- **Rule R7 (No Secrets):** Never commit real API keys or tokens. Use `.env.example` placeholders.

---

## 6. Pull Request Checklist

When opening a pull request, ensure the following checklist is completed:

- [ ] Code follows existing conventions and formatting.
- [ ] No existing documentation was deleted (preservation guard passes).
- [ ] New environment variables are documented in `docs/reference/configuration.md`.
- [ ] Changes to API routes are reflected in `docs/reference/api/`.
- [ ] Verification script (`browser_verify_complete_suite.py`) passes with zero console errors.

**Evidence:** `README.md`, `scripts/docs/check-no-deletions.py`
