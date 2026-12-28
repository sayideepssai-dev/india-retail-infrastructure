# Architecture (Version 0.1)

## Design goals

- **Small and auditable.** Plain Python and JSON Schema; no web framework,
  database server, scraping pipeline or heavyweight ORM.
- **Schemas as the contract.** JSON Schema Draft 2020-12 is the single source of
  truth for field names, vocabularies and required fields.
- **Offline validation.** Schemas reference each other through URN `$id`s
  (`urn:iri:schemas:...`) and are loaded into an in-memory `referencing`
  registry; validation makes no network requests.
- **Provenance-first.** Validation treats evidence completeness and
  status/evidence consistency as first-class integrity rules, not documentation
  advice.
- **Safe by default.** No factual records are shipped in v0.1; synthetic records
  exist only inside `tests/` and use `.invalid` URLs and `SYNTHETIC TEST` names.

## Repository layout

```text
docs/           Documentation and data standards
schemas/
  common.json       Shared definitions, vocabularies and evidence object
  entity.json       Entity record schema
  relationship.json Commercial relationship record schema
  evidence.json     Standalone evidence record schema
  dataset.json      Dataset wrapper schema
data/
  README.md         Data contribution rules
  entities/         Entity datasets (empty in v0.1)
  relationships/    Relationship datasets (empty in v0.1)
  evidence/         Standalone evidence records (empty in v0.1)
src/india_retail_infrastructure/
  __init__.py       Canonical package entry point
  __main__.py       python -m india_retail_infrastructure entry point
src/iri/
  __init__.py       Package version
  __main__.py       python -m iri alias entry point
  models.py         Vocabularies and identifier regexes (mirrors schemas)
  errors.py         Issue, ValidationReport and DatasetLoadError
  loader.py         Schema registry, file discovery and dataset classification
  validation.py     Schema and semantic validation pipeline
  cli.py            argparse CLI (validate, report, check-schemas, version)
tests/              pytest suite and synthetic-only factories
scripts/            Windows PowerShell 5.1 developer commands
```

## Validation pipeline

```text
input paths (files or directories, default: data/)
        |
        v
discover_json_files() -- deterministic sorted order
        |
        v
load_bundle() -- parse JSON, classify dataset type and records
        |        collect structural issues, dataset wrappers and metadata.sources
        v
Validator.validate_bundle()
        |-- dataset wrapper schema check (DATASET_SCHEMA_ERROR)
        |-- dataset-level source schema and date checks
        |-- per-standalone-evidence: schema and evidence date checks
        |-- per-entity: schema, ID/type match, location rule, evidence rules, dates
        |-- per-relationship: schema, self-loop, date order, evidence rules, dates
        |-- duplicate entity, relationship and evidence identifiers (global)
        |-- referential integrity against loaded entity IDs (global)
        |-- evidence_refs integrity against standalone evidence IDs (global)
        '-- duplicate relationship claim detection (warning)
        |
        v
ValidationReport -> validate text/JSON or report summary -> exit code 0 / 1 / 2
```

Validation is **set-based**: referential integrity is checked across all files
loaded in one invocation, so entities and relationships may live in separate
files or directories.

## Module responsibilities

- `iri.models.py` holds the public constants (`ENTITY_TYPES`,
  `RELATIONSHIP_TYPES`, `VERIFICATION_STATUSES`, `EVIDENCE_TYPES`,
  `INDIAN_STATES`, identifier patterns including `EVIDENCE_ID_PATTERN`, schema URNs). `tests/test_schemas.py`
  asserts these constants match the schema enums so code and schemas cannot
  silently drift.
- `iri.loader.find_schema_dir()` resolves `schemas/` from a source checkout,
  an editable install or the installed `share/india-retail-infrastructure/schemas`
  data files, so `python -m iri` works from any working directory.
- `iri.validation.schema_validators()` compiles a validator for every schema URN
  plus one for the shared `evidence` definition (`evidence_definition`), using `FormatChecker()` to
  validate `date` and `uri` formats and an offline `referencing.Registry` for
  `$ref` resolution.
- `iri.errors.Issue` carries `severity`, `code`, `location` (file, index and
  record ID where known) and a human-readable `message`. `ValidationReport`
  supports text output and `--json` output for CI.

## Key decisions

| Decision | Rationale |
| --- | --- |
| Separate entity and relationship registries | Relationships need their own evidence and status; an entity can participate in many claims without conflating them. |
| `attributes` extension object | Keeps the core schema strict (`additionalProperties: false`) while permitting state-specific or type-specific fields later without breaking v0.1 files. |
| Status/evidence consistency check | Prevents a `reported` source from being recorded as a `verified` fact, a core project requirement. |
| Warnings vs errors | Missing optional geography or duplicate claims are review signals; only integrity violations fail validation by default. `--strict` fails on warnings too. |
| No scraping in core | Data acquisition requires source-specific terms review and licensing decisions that cannot be safely automated in the foundation release. |
| Synthetic data only in tests | Keeps `data/` free of invented Indian entities and prevents test fixtures from leaking into published datasets; a test guards this. |

## Extensibility plan

- **Schema versioning:** `schema_version` in dataset wrappers and versioned
  schema URNs (`v0.1`) allow additive changes without breaking existing files.
- **State-wise expansion:** Partition `data/entities/` and
  `data/relationships/` by state/scope filenames and use the `state` and
  `district` fields for indexing; IDs remain independent of geography.
- **Entity resolution:** Future releases can add candidate-matching helpers,
  but automatic merging must always require evidence review.
- **Future storage:** The JSON files and schemas can be loaded into a database
  or graph store later; the CLI validates the canonical files before import.
