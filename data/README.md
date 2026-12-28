# Factual datasets

Version 0.1 ships **no factual records**. This directory is the home for
source-backed entity and relationship datasets added by contributors.

- `data/entities/` — entity records conforming to `schemas/entity.json`.
- `data/relationships/` — relationship records conforming to `schemas/relationship.json`.
- `data/evidence/` — standalone evidence records conforming to `schemas/evidence.json`.

## Rules for any record placed here

1. Every record must carry `evidence` with a public source URL, publishing
   organisation, retrieval date, evidence type and verification status.
2. Never invent entities, relationships, registration identifiers or sources.
3. Never place synthetic or test records in `data/`. Synthetic records live only
   in `tests/` and are labelled as synthetic.
4. Only include sources whose terms permit publication of the derived records.
   See `CONTRIBUTING.md` and `docs/contributing-records.md`.

Recommended file naming for future expansion:
`<state-or-scope>-<kind>.json`, for example `maharashtra-fpo.json` or
`national-apmc.json`, using the dataset wrapper defined in `schemas/dataset.json`.

Validate everything with `python -m india_retail_infrastructure validate` before submitting a change.
