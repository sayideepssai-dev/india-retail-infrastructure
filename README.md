# Project 700 — India Retail Infrastructure

Open, evidence-based data infrastructure mapping India's retail, agriculture
supply chains and commercial institutions.

The long-term objective is a reliable, interconnected record of the institutions
and commercial relationships through which goods move across India — useful to
researchers, developers, manufacturers, Farmer Producer Organisations (FPOs),
distributors, retailers and public institutions.

## Why this project exists

India's agricultural and retail system is vast, federated and documented across
many incompatible sources: state agricultural marketing committees, company
registries, cooperative records, trade directories, procurement notices and
research publications. There is no single open, provenance-first registry that
connects institutions to their commercial relationships. Without shared
identifiers and explicit evidence, datasets cannot be joined safely, claims
cannot be audited and reported relationships are easily mistaken for verified
ones.

Project 700 provides the schemas, validation tooling and contributor rules for
building such a registry incrementally — one verified, source-backed record at a
time.

## What Version 0.1 includes

- Machine-readable JSON Schemas (Draft 2020-12) for entities, relationships,
  evidence and dataset files in `schemas/`.
- A common entity model for all 12 institution and infrastructure types.
- A directed commercial relationship model with explicit verification status.
- A provenance model requiring source title, URL, publisher, retrieval date,
  evidence type and verification status on every factual record, plus standalone
  evidence records with unique `iri:ev:` identifiers and `evidence_refs` links.
- A Python CLI (`python -m india_retail_infrastructure`, alias `python -m iri`)
  that validates schemas, duplicates, referential integrity, evidence
  completeness and status/evidence consistency, and prints data-quality reports.
- 163 automated pytest cases using clearly labelled synthetic fixtures only.
- Documentation covering the data standard, architecture, validation,
  contribution workflow and project scope.

Version 0.1 ships **zero factual records** in `data/`; no Indian companies, FPOs,
markets, registration numbers or relationships are invented. See
[docs/scope.md](docs/scope.md) for the exact initial scope and next milestone.

## Repository layout

| Path | Purpose |
| --- | --- |
| `docs/` | Project documentation and data standards |
| `schemas/` | Machine-readable JSON Schemas |
| `data/entities/` | Source-backed entity datasets (empty in v0.1) |
| `data/relationships/` | Source-backed relationship datasets (empty in v0.1) |
| `data/evidence/` | Standalone, reusable evidence records (empty in v0.1) |
| `src/india_retail_infrastructure/` | Canonical package entry point (`python -m india_retail_infrastructure`) |
| `src/iri/` | Python validation library and CLI implementation |
| `tests/` | Automated tests with synthetic-only fixtures |
| `scripts/` | Repeatable PowerShell development and validation commands |
| `pyproject.toml` | Python packaging and tool configuration |
| `CONTRIBUTING.md` | Contribution instructions |
| `LICENSE` | MIT licence for software, schemas and documentation |

## Data model at a glance

**Entities** (`schemas/entity.json`) carry a unique `iri:` identifier, `name`,
`entity_type` (one of the 12 categories), `verification_status` and `evidence`,
plus optional `date_last_verified`, `state`, `district`, verified `location`
(including `address` only when verified), `registration_identifier`, aliases,
website, `evidence_refs`, description and an extension `attributes` object.
Fields are deliberately optional so incomplete real-world records are not
excluded.

**Relationships** (`schemas/relationship.json`) are directed edges with
`relationship_type` (`supplies`, `purchases_from`, `distributes_for`,
`manufactures_for`, `stores_for`, `transports_for`, `procures_from`),
`source_entity_id`, `target_entity_id`, `verification_status` and `evidence`.
The source entity performs the verb toward the target entity (for example,
`source` `supplies` `target`). Both endpoints must refer to entities in the
loaded registry. A `reported` relationship is never treated as a verified
commercial relationship.

**Evidence** (`schemas/common.json` and `schemas/evidence.json`) records
`source_title`, `source_url`, `publishing_organisation`, `retrieval_date`,
`evidence_type` and `verification_status`, with optional `publication_date`,
`notes` and `evidence_id`. Standalone evidence records in `data/evidence/`
require an `iri:ev:` `evidence_id` and can be linked from entities and
relationships with `evidence_refs`. A record marked `verified` must have at
least one evidence item marked `verified`.

Verification vocabulary: `verified`, `reported`, `unverified`, `disputed`,
`historical`.

## Quick start (Windows PowerShell 5.1)

1. Install Python 3.10 or newer from <https://www.python.org/downloads/> and
   make sure `python` is on your `PATH`. Verify:

   ```powershell
   python --version
   python -m pip --version
   ```

2. From the repository root, install the project and development dependencies:

   ```powershell
   python -m pip install -e ".[dev]"
   ```

   Or run the repeatable installer:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\install-dev.ps1
   ```

3. Run all checks:

   ```powershell
   python -m pytest
   python -m india_retail_infrastructure check-schemas
   python -m india_retail_infrastructure validate
   ```

   Or run all three through one script:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\check.ps1
   ```

4. Validate specific files or directories, or print a data-quality report:

   ```powershell
   python -m india_retail_infrastructure validate .\data\entities
   python -m india_retail_infrastructure validate --entities .\path\to\entities.json --relationships .\path\to\relationships.json --evidence .\path\to\evidence.json
   python -m india_retail_infrastructure validate --json
   python -m india_retail_infrastructure validate --strict
   python -m india_retail_infrastructure report --json
   ```

The short alias `python -m iri` behaves identically and does not require
changing your `PATH`.

## Documentation

- [Documentation index](docs/README.md)
- [Data standards](docs/data-standards.md)
- [Architecture](docs/architecture.md)
- [Validation guide](docs/validation.md)
- [Adding verified records](docs/contributing-records.md)
- [Version 0.1 scope and next milestone](docs/scope.md)

## Known limitations

- **No factual records yet.** `data/` intentionally contains no Indian entities,
  relationships or sources; the project is currently a validated foundation.
- **Offline validation only.** Schema, duplicate, referential-integrity and
  evidence checks are local; source URLs are syntax-checked, not fetched or
  verified live.
- **Manual entity resolution.** Two records may describe the same real-world
  institution under different IDs; fuzzy matching and merging are out of scope
  until evidence-reviewed curation processes exist.
- **Source licensing is a human decision.** Contributors must review each
  source's terms before adding derived records.
- **No query API or database.** Canonical JSON files are the source of truth;
  indexing and serving are future work.

## Future roadmap

1. **v0.2:** One permission-checked, officially sourced state-wise entity pilot
   dataset with documented coverage, gaps and licence terms.
2. **Multi-state expansion:** State/district partitions built from open official
   registries and gazette notifications.
3. **Relationship curation:** Source-backed commercial links from official
   procurement notices and public disclosures, keeping `reported` claims
   distinct from `verified` ones.
4. **Entity-resolution tooling:** Evidence-reviewed candidate matching, never
   automatic merging.
5. **Query and export tooling:** Indexed search, graph export and downstream
   database loading from the validated canonical files.

See [docs/scope.md](docs/scope.md) for the detailed milestone definition.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup, code standards,
issue workflow and the evidence policy for factual records, and
[SECURITY.md](SECURITY.md) for the security policy. Never commit credentials,
tokens or private information.

## Licence and data policy

MIT licence for software, schemas and documentation — see [LICENSE](LICENSE).
Factual datasets must only be contributed when their source terms permit
publication, and each record must retain its source provenance.

Project 700 does not scrape websites without checking their terms and access
restrictions, does not copy proprietary datasets and does not publish synthetic
records as real-world evidence.
