# Version 0.1 scope and next milestone

## Included in Version 0.1

- Repository foundation: `docs/`, `schemas/`, `data/`, `src/`, `tests/`,
  `scripts/`, `pyproject.toml`, `CONTRIBUTING.md`, `LICENSE`, `README.md`.
- Five JSON Schemas (Draft 2020-12): common definitions, entity, relationship,
  standalone evidence, dataset wrapper.
- Entity model covering all 12 required types with optional state, district,
  verified location, official registration identifier, source references,
  verification status and last-verified/retrieval dates.
- Directed commercial relationship model with all seven required relationship
  types and strict entity-id referential integrity.
- Evidence/provenance model with all required fields and the five verification
  statuses (`verified`, `reported`, `unverified`, `disputed`, `historical`).
- Python CLI (`python -m india_retail_infrastructure validate` / `report` /
  `check-schemas` / `version`, short alias `python -m iri`) implementing schema
  validation, duplicate-ID detection, referential integrity, evidence reference
  integrity, evidence completeness, status/evidence consistency, data-quality
  reporting and clear error messages.
- 163 automated pytest tests using synthetic-only fixtures, plus a test guard
  ensuring `data/` contains no fabricated records.
- Windows PowerShell 5.1 development and validation scripts.
- Documentation of the data standard, architecture, validation workflow and
  record contribution process.

## Explicitly outside the initial scope

- **Any factual Indian entity, relationship, registration number or source
  record.** `data/` is empty of JSON files in v0.1 by design.
- Web scraping, crawling, scheduled ingestion or automated data acquisition.
- Entity resolution, fuzzy matching, deduplication across sources or graph
  analytics.
- A public API, web UI, database server or hosted dataset releases.
- State-wise or district-wise curated datasets (the structure is ready; the
  verified content is not yet contributed).
- Commercial scoring, ratings, credit or recommendations.
- Licensing determinations for third-party datasets (must be reviewed per
  source by contributors before inclusion).

## Exact next development milestone — Version 0.2

**First permission-checked, source-backed state-wise pilot dataset.**

Deliver one curated entity dataset for a single state, built exclusively from an
openly licensed, officially published source whose terms have been reviewed and
recorded in `metadata.sources` and `evidence.notes`. Specifically:

1. Select one official state-level open source (for example a state agricultural
   marketing department's published APMC/FPO directory) and document its terms,
   licence and retrieval date in the PR.
2. Add verified entity records under `data/entities/` using the `0.1` dataset
   wrapper, with `state`, district where published, official registration
   identifiers where published, and complete evidence.
3. Add relationship records under `data/relationships/` **only** where the
   source explicitly documents the commercial link; otherwise ship zero
   relationships in 0.2.
4. Run `python -m pytest`, `python -m india_retail_infrastructure check-schemas` and
   `python -m india_retail_infrastructure validate --strict` with zero errors and zero warnings,
   including manual duplicate/entity-resolution review of the source entries.
5. Publish a short methodology note in `docs/` documenting source coverage,
   known gaps, licensing and how to reproduce the dataset.

Later milestones (beyond 0.2): multi-state expansion, entity-resolution
tooling with evidence review, relationship discovery from official procurement
and trade sources, and export/query tooling.
