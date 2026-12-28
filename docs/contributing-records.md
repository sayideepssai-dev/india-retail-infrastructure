# Adding verified records

Version 0.1 intentionally ships no factual data. The highest-value contribution
is a small, carefully sourced dataset with complete provenance.

## Before you start

1. **Check source terms.** Confirm the source's terms of use, access
   restrictions, licence and any attribution requirements. Do not scrape a
   website without checking its terms and robots/access restrictions; do not
   copy proprietary datasets.
2. **Prefer authoritative, open sources.** Official registries, gazette
   notifications, APMC/state agricultural department lists, public procurement
   notices and openly licensed research datasets are preferred.
3. **Never fabricate.** Do not invent entities, relationships, registration
   numbers, coordinates or source URLs. If a field is unknown, omit it.
4. **Keep provenance.** Every record must cite the exact source, publisher,
   retrieval date and evidence type; note page, table or entry references in
   `notes` where helpful.

## Adding an entity

1. Read [data-standards.md](data-standards.md) for the required fields and
   verification vocabulary.
2. Assign a permanent `iri:<entity_type>:<local>` identifier following the
   convention in the standard. Never reuse an identifier.
3. Create or update a dataset file under `data/entities/` using the
   `schemas/dataset.json` wrapper. Record dataset-level provenance in
   `metadata.sources` and record-level provenance in each item's `evidence`.
4. Include `state` (official English name) and, where verified, `district` and
   `location` (with `location.verified: true` for coordinates).
5. Mark `verification_status` honestly. `verified` requires at least one
   `verified` evidence entry; otherwise use `reported`, `unverified`,
   `disputed` or `historical`.

## Adding a relationship

1. Ensure both endpoint entities are registered in the loaded entity registry,
   or add them in the same validation run.
2. Choose the directed `relationship_type` from the seven verbs in the standard
   and confirm the direction (source performs the verb toward target).
3. Record the relationship in `data/relationships/` with its own `evidence` and
   `verification_status`. A reported commercial link must be marked `reported`,
   never `verified`.
4. Add `product_or_category` and `start_date`/`end_date` if the source supports
   them. Explain caveats in `notes`.

## Adding standalone evidence

If multiple records cite the same source, store it once in `data/evidence/` with
`dataset_type: "evidence"` and a unique `evidence_id` (`iri:ev:<local>`), then
list that ID in each record's `evidence_refs`. Keep inline `evidence` on every
claim as well. Validate that every `evidence_refs` entry resolves to a loaded
standalone evidence record.

## Validate locally

```powershell
python -m pip install -e ".[dev]"
python -m pytest
python -m india_retail_infrastructure check-schemas
python -m india_retail_infrastructure validate --strict
```

To check a single file before committing:

```powershell
python -m india_retail_infrastructure validate .\data\entities\maharashtra-fpo.json
```

Fix every error; resolve or explicitly justify every warning. Common Causes:

| Message | Fix |
| --- | --- |
| `ENTITY_SCHEMA_ERROR ... $.evidence[0]` | Add all required evidence fields or correct the URL/date format |
| `EVIDENCE_CONFLICT` | Downgrade the record status or provide authoritative `verified` evidence |
| `MISSING_ENTITY_REFERENCE` | Add the referenced entity or correct the endpoint identifier |
| `DUPLICATE_ENTITY_ID` | Reuse the existing entity instead of creating a second record |
| `LOCATION_UNVERIFIED` | Verify coordinates against an authoritative source or omit them |
| `ENTITY_ID_TYPE_MISMATCH` | Align the ID's type segment with `entity_type` |

## Pull-request checklist

- [ ] Source terms and licensing reviewed and documented in `evidence.notes` or PR description
- [ ] Every record has complete evidence with public `http(s)` URLs and retrieval dates
- [ ] Verification statuses accurately distinguish verified and reported claims
- [ ] No synthetic, invented or test records in `data/`
- [ ] No credentials, tokens, personal contact details or private information
- [ ] `python -m pytest` passes
- [ ] `python -m india_retail_infrastructure check-schemas` passes
- [ ] `python -m india_retail_infrastructure validate --strict` passes

For code or schema changes, see [CONTRIBUTING.md](../CONTRIBUTING.md).
