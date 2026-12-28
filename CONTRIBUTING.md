# Contributing to Project 700

Thank you for helping build open, evidence-based data infrastructure for India's
retail and agriculture supply chains. This project values verifiable accuracy
over volume: a small, fully sourced dataset is far more valuable than a large
unverified one.

## Development setup (Windows PowerShell 5.1)

```powershell
python --version
python -m pip install -e ".[dev]"
python -m pytest
python -m india_retail_infrastructure check-schemas
python -m india_retail_infrastructure validate
```

Or run the repeatable setup and check scripts:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install-dev.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\check.ps1
```

Requires Python 3.10+. Runtime dependencies: `jsonschema`, `referencing`.
Development dependency: `pytest`. Use `python -m india_retail_infrastructure` when the `iri` launcher is not on
`PATH`.

## Two kinds of contributions

### 1. Adding factual records

Follow [docs/contributing-records.md](docs/contributing-records.md) and
[docs/data-standards.md](docs/data-standards.md). In short:

- Check source terms, access restrictions and licensing before using any source.
- Do not scrape without checking terms; do not copy proprietary datasets.
- Never invent entities, relationships, registration numbers, coordinates or
  sources.
- Every record must carry complete `evidence`; `verified` requires `verified`
  evidence; reported claims must remain `reported`.
- Never put synthetic or test records in `data/`. Synthetic records belong only
  in `tests/` and must be clearly labelled.

### 2. Improving code, schemas or documentation

- Keep code readable and standard-library-first; avoid unnecessary frameworks.
- Schema changes must remain compatible with `schemas/dataset.json` version
  `0.1` or be accompanied by an explicit version bump and documentation update.
- Keep `iri/models.py` constants in sync with schema enums (a test enforces
  this).
- Add or update pytest tests for every behaviour change. All tests must use
  synthetic fixtures from `tests/factories.py` with `SYNTHETIC TEST` names and
  `example.invalid` URLs.
- Update `docs/` and `README.md` when user-visible behaviour changes.

## Reporting issues and proposing changes

- Search existing GitHub issues before opening a new one.
- For a bug report, include the Python version, the exact command, the expected
  and actual results, and a minimal synthetic reproduction using the patterns
  in `tests/factories.py`. Never paste real credentials or private data.
- For a schema or data-standard change, explain the real-world source
  requirement it addresses and update the schemas, `iri/models.py`, tests and
  documentation together.
- For a factual dataset contribution, link the source and its licence terms in
  the pull request so reviewers can verify provenance.

## Style and validation

- Python: clear names, type hints where helpful, no silent exception swallowing.
- JSON: 2-space indentation, UTF-8, ISO `YYYY-MM-DD` dates.
- Before opening a pull request, all of the following must pass:

```powershell
python -m pytest
python -m india_retail_infrastructure check-schemas
python -m india_retail_infrastructure validate --strict
```

## Security and privacy

Never commit credentials, API tokens, private keys, `.env` files, personal
contact information or unpublished private datasets. If you discover a secret
in history, report it privately to the maintainers rather than opening a public
issue with the secret contents. Before finishing any change, check the diff for
accidental sensitive strings.

## Pull-request checklist

- [ ] Clear description of what changed and why
- [ ] Sources and licensing documented for any factual data
- [ ] Evidence complete on every factual record
- [ ] No synthetic records in `data/`
- [ ] Tests added/updated and `python -m pytest` passes
- [ ] `python -m india_retail_infrastructure check-schemas` and `python -m india_retail_infrastructure validate --strict` pass
- [ ] Documentation updated where needed
- [ ] Diff checked for credentials, tokens or private information
