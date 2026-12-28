# Validation guide

All validation is offline and requires only the Python dependencies declared in
`pyproject.toml`.

## Windows PowerShell 5.1 setup

```powershell
python --version
python -m pip install -e ".[dev]"
```

If `python` is not recognised, install Python 3.10+ from
<https://www.python.org/downloads/>, select "Add Python to PATH" during
installation, and open a new PowerShell window. The `py` launcher can also be
used: replace `python` with `py -3` in the commands below.

Use `python -m india_retail_infrastructure` rather than the installed launcher if the user Scripts directory
(`%APPDATA%\Python\Python3xx\Scripts`) is not on `PATH`.

## Commands

| Command | Purpose |
| --- | --- |
| `python -m pytest` | Run the automated test suite |
| `python -m india_retail_infrastructure check-schemas` | Check all JSON Schemas against the Draft 2020-12 metaschema and resolve `$ref`s |
| `python -m india_retail_infrastructure validate` | Validate everything under `data/` (default) |
| `python -m india_retail_infrastructure validate <path> [<path> ...]` | Validate specific files or directories |
| `python -m india_retail_infrastructure validate --entities <path> --relationships <path> --evidence <path>` | Classify given paths explicitly |
| `python -m india_retail_infrastructure validate --json` | Emit a machine-readable JSON report |
| `python -m india_retail_infrastructure validate --strict` | Treat warnings as failures |
| `python -m india_retail_infrastructure report [--json]` | Print a data-quality summary by entity/relationship type, status and evidence type |
| `python -m india_retail_infrastructure version` | Print the installed version |

`python -m iri` is a short alias for `python -m india_retail_infrastructure` and
accepts identical arguments.

For a one-command local check:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\check.ps1
```

To validate custom paths through the helper script:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\validate-data.ps1 .\data\entities
```

If PowerShell blocks local scripts, either use the `powershell -ExecutionPolicy
Bypass -File ...` form above or allow signed/local scripts for the current
process only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

## Reading validation output

Text output lists issues followed by a summary:

```text
[ERROR] <CODE> <file>[<index>] (id=<identifier>) <JSONPath>: <explanation>
[WARNING] <CODE> <file>[<index>] (id=<identifier>): <explanation>
Validation passed: <N> entities, <M> relationships, <E> errors, <W> warnings.
```

- Errors are listed before warnings; issues are sorted by code and location.
- `<JSONPath>` points to the offending field (for example `$.evidence[0].source_url`).
- See the error-code table in [data-standards.md](data-standards.md) for meanings.

`--json` produces:

```json
{
  "schema_version": "0.1",
  "entities": 0,
  "relationships": 0,
  "evidence_records": 0,
  "errors": 0,
  "warnings": 0,
  "ok": true,
  "issues": []
}
```

On a fatal load problem (missing path or malformed JSON), `--json` emits
`{"ok": false, "fatal": "<reason>"}`; text mode prints `[ERROR] LOAD_ERROR ...`
to standard error. `check-schemas` prints `[ERROR] SCHEMA_LOAD_ERROR ...` when
schemas cannot be read, and `[ERROR] SCHEMA_ERROR ...` for metaschema or `$ref`
problems.

`report` uses the same options and exit codes as `validate`, and adds the
following breakdown fields to `--json`: `entities_by_type`,
`entities_by_status`, `relationships_by_type`, `relationships_by_status` and
`evidence_by_type` (counts of standalone evidence records by evidence type). It
is intended for data-quality review before publishing a dataset.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Validation passed (no errors; no warnings with `--strict`) |
| `1` | Validation found errors (or warnings with `--strict`), or `check-schemas` found schema problems |
| `2` | Input path missing, malformed JSON, unreadable schema (`SCHEMA_LOAD_ERROR`) or CLI usage error |

## CI usage

Run from the repository root after installing dependencies:

```powershell
python -m pytest
python -m india_retail_infrastructure check-schemas
python -m india_retail_infrastructure validate --strict
```

`--strict` is recommended once a dataset is curated so editorial warnings are
resolved before release.
