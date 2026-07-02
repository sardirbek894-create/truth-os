# Contributing to Tabiy ID Olympus Engine

We're thrilled you're interested in contributing! This document outlines the processes and standards we follow.

## How to Contribute

- **Bug reports**: Open an issue with a clear description and steps to reproduce.
- **Feature requests**: Use the issue tracker and tag `enhancement`.
- **Pull Requests**: Fork the repo, create a feature branch, and submit a PR against `main`.

## Development Environment

### Backend (Python)
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements/dev.txt
pre-commit install
```

Run tests:

```bash
pytest --cov=app tests/
```

### Frontend (TypeScript)
```bash
cd frontend
npm install
npm run dev
```

Run lints:

```bash
npm run lint
npm run format
```

## Code Standards

- Backend: ruff for linting, black for formatting, mypy for type checking.
- Frontend: ESLint with @typescript-eslint, Prettier. All components typed with TypeScript.
- Commit messages: Conventional Commits (feat:, fix:, docs:, chore:).

## Critical TRAPs (Do NOT Break These)

| TRAP | Description | Where Enforced |
|------|-------------|----------------|
| #1 | Sanity flag – centroid must stay within [0.2, 0.8]; FAIL triggers audit. | SanityFlag.ts, sanity_verifier.py |
| #2 | Circular buffer in rPPG interpolation – never use -1 index. | ParabolicInterpolator.ts, rppg.py |
| #3 | FaceMesh must use only x,y – Z coordinate is forbidden. | FaceMesh.ts, liveness.py |
| #4 | Delta Encoding must follow 3 rules (first frame, face‑drop, compression). | DeltaEncoder.ts, DeltaEncoder.py |

## Pull Request Checklist

- All unit/integration tests pass (pytest and npm test).
- New features include tests.
- Code is formatted according to standards.
- Documentation updated if needed.
- PR description explains what and why.
- No broken TRAPs.

## Community

Code of Conduct: Be respectful and inclusive.

Questions? Join our Discord (invite link TBD).

Thank you for helping make identity verification safer and more private!
