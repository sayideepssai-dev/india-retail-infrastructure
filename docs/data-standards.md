# Project 700 data standards (Version 0.1)

The authoritative definitions are the JSON Schemas in `schemas/`. This document
explains their meaning and the editorial rules contributors must follow.

## Principles

1. **Provenance before claims.** Every factual record has at least one evidence
   entry pointing to a public source. No provenance, no record.
2. **Optionality by design.** Real-world institutions are unevenly documented.
   Only the minimum fields needed for safe identification are required.
3. **No fabricated facts.** Never invent entities, relationships, registration
   identifiers, coordinates or sources.
4. **Stable, opaque identifiers.** Project IDs are permanent keys, not
   descriptions of unverified attributes.
5. **Geographic extensibility.** State and district are first-class optional
   fields so datasets can grow state by state and district by district.

## Identifiers

Entity IDs match `^iri:[a-z][a-z0-9_]*:[A-Za-z0-9][A-Za-z0-9_-]{2,63}$`.
The middle segment must equal the record's `entity_type`:

| `entity_type` | Meaning | Example ID shape (not a real entity) |
| --- | --- | --- |
| `fpo` | Farmer Producer Organisation | `iri:fpo:<local>` |
| `apmc` | Agricultural Produce Market Committee / agricultural market | `iri:apmc:<local>` |
| `mandi` | Mandi / trading market (use when distinct from an APMC) | `iri:mandi:<local>` |
| `cooperative` | Cooperative society or union | `iri:cooperative:<local>` |
| `manufacturer` | Manufacturer or processing unit | `iri:manufacturer:<local>` |
| `brand` | Brand or product label owner | `iri:brand:<local>` |
| `distributor` | Distributor | `iri:distributor:<local>` |
| `wholesaler` | Wholesaler | `iri:wholesaler:<local>` |
| `retailer` | Retailer or retail chain | `iri:retailer:<local>` |
| `warehouse` | Warehouse or storage facility | `iri:warehouse:<local>` |
| `logistics_provider` | Logistics / transport provider | `iri:logistics_provider:<local>` |
| `institutional_buyer` | Institutional buyer (public procurement, large buyer, etc.) | `iri:institutional_buyer:<local>` |

Relationship IDs match `^iri:rel:[A-Za-z0-9][A-Za-z0-9_-]{2,63}$`.

Recommended local suffix convention for future datasets:
`<STATE_CODE>-<sequence>` (for example `MH-000001`) or a stable
source-specific local key. A state code in an ID is only a convenient label; it
is **not** a verified geographic claim. Store verified geography in `state` and
`district`. Never reuse an identifier for a different real-world entity, and
never use an official registration number as a project identifier.

## Entity fields

| Field | Required | Notes |
| --- | --- | --- |
| `id` | Yes | Unique project identifier; type segment matches `entity_type` |
| `name` | Yes | Official or commonly used name (non-blank) |
| `entity_type` | Yes | One of the 12 types above |
| `verification_status` | Yes | One of the five statuses below |
| `date_last_verified` | No | ISO `YYYY-MM-DD` date this record was last checked; cannot be in the future |
| `evidence` | Yes | Array of at least one evidence record |
| `evidence_refs` | No | One or more unique `iri:ev:` IDs linking to loaded standalone evidence records (typically in `data/evidence/`) |
| `aliases` | No | Unique non-blank alternate names |
| `state` | No | Official English name of an Indian state or union territory (36 values in `schemas/common.json`); omit for national or multi-state entities |
| `district` | No | Official district name; add `state` whenever `district` is present |
| `location` | No | Object with optional `address`, `latitude`, `longitude` and required `verified` boolean |
| `registration_identifier` | No | Official registration number, exactly as published; never invented. Required when `registration_authority` is present |
| `registration_authority` | No | Issuing authority; required when `registration_identifier` is present |
| `website` | No | `http(s)` URL |
| `description` | No | Free text |
| `tags` | No | Unique non-blank strings |
| `attributes` | No | Extension object for type-specific or state-specific fields |

`latitude` and `longitude` must appear together, be within valid ranges and may
only be stored when `location.verified` is `true`. Coordinates from an
approximate or unverified source must not be recorded as coordinates.

### APMC vs mandi

Use `apmc` for a notified Agricultural Produce Market Committee or its
regulated market area, and `mandi` for a market recorded as a mandi where the
APMC legal status is not established by the cited source. Do not create two
entities for the same physical market unless the source clearly distinguishes
them; note the choice in `evidence.notes`.

## Relationship fields

Relationships are separate records in `data/relationships/`. They never live
inside entity records, because a reported commercial link needs its own evidence
and verification status.

| Field | Required | Notes |
| --- | --- | --- |
| `id` | Yes | Unique `iri:rel:` identifier |
| `relationship_type` | Yes | One of the seven verbs below |
| `source_entity_id` | Yes | Must exist in the loaded entity registry |
| `target_entity_id` | Yes | Must exist in the loaded entity registry; cannot equal source |
| `verification_status` | Yes | One of the five statuses below |
| `date_last_verified` | No | ISO `YYYY-MM-DD` date this record was last checked; cannot be in the future |
| `evidence` | Yes | Array of at least one evidence record |
| `evidence_refs` | No | One or more unique `iri:ev:` IDs linking to loaded standalone evidence records |
| `product_or_category` | No | Goods or commodity scope |
| `start_date`, `end_date` | No | ISO `YYYY-MM-DD`; `start_date` cannot be after `end_date` |
| `notes` | No | Context or caveats |
| `tags`, `attributes` | No | Tags and extension fields |

### Verb directions

The source entity performs the stated verb toward the target entity:

| `relationship_type` | Reading | Typical inverse / counterpart verb |
| --- | --- | --- |
| `supplies` | source supplies goods to target | `purchases_from`, `procures_from` |
| `purchases_from` | source purchases goods from target | `supplies` |
| `distributes_for` | source distributes goods for target | (counterpart `supplies` to source) |
| `manufactures_for` | source manufactures goods for target | (counterpart `procures_from`/`purchases_from`) |
| `stores_for` | source stores goods for target | — |
| `transports_for` | source transports goods for target | — |
| `procures_from` | source procures goods from target | `supplies` |

Two records describing the same claim from opposite perspectives are allowed
only if each has independent, clearly cited evidence; otherwise record one
direction and describe the inverse in `notes`. Repeated claims with distinct
IDs produce a `DUPLICATE_CLAIM` warning for review.

**Reported is not verified.** A `reported` relationship (for example from a news
report or an unverified directory listing) must never be used as evidence of a
confirmed commercial contract. `verification_status` on a relationship is
independent of the status on either entity.

## Evidence and provenance

Every factual record and every dataset-level source entry uses the `evidence`
object from `schemas/common.json`:

| Field | Required | Notes |
| --- | --- | --- |
| `evidence_id` | Standalone records only | Unique `iri:ev:<local>` key required on standalone evidence records; optional on inline evidence entries |
| `source_title` | Yes | Title of the source document or dataset |
| `source_url` | Yes | Public `http(s)` URL of the source or landing page |
| `publishing_organisation` | Yes | Organisation that published the source |
| `retrieval_date` | Yes | ISO `YYYY-MM-DD` when the source was consulted; cannot be in the future |
| `evidence_type` | Yes | One of the types below |
| `verification_status` | Yes | Confidence in this source for the specific claim |
| `publication_date` | No | ISO `YYYY-MM-DD`; cannot be after `retrieval_date` |
| `notes` | No | Page, table, entry reference, licence or caveats |

`evidence_type` values: `official_registry`, `official_document`,
`official_website`, `trade_directory`, `news_report`, `research_publication`,
`field_survey`, `secondary_dataset`, `other`.

Before citing a source, confirm that its terms permit linking and redistribution
of derived factual records. Prefer official, openly licensed sources. Do not
mirror paywalled or proprietary datasets, and do not cite URLs you have not
consulted.

### Standalone evidence records

Reusable evidence can be stored in `data/evidence/` using
`schemas/evidence.json` and `dataset_type: "evidence"`. Each standalone record
must carry an `evidence_id` matching `^iri:ev:[A-Za-z0-9][A-Za-z0-9_-]{2,63}$`.
Entities and relationships may link to them with `evidence_refs` (an array of
unique `iri:ev:` IDs). Validation checks that every `evidence_refs` entry
resolves to a standalone evidence record in the same loaded bundle, that
`evidence_id` is unique across standalone evidence records, and that inline
`evidence_id` values are not repeated within a single record. Inline `evidence`
entries are still required so every claim remains self-contained and auditable.

## Verification statuses

| Status | Meaning |
| --- | --- |
| `verified` | Confirmed against an authoritative source; requires at least one evidence entry also marked `verified` |
| `reported` | Appears in a secondary or self-reported source; not independently confirmed |
| `unverified` | Needs confirmation; not suitable as a confirmed fact |
| `disputed` | Conflicting sources exist; explain the dispute in `notes` (relationships/evidence), `description` or `evidence.notes` (entities) |
| `historical` | Valid for a past period; use `end_date` or `notes` (relationships), or `description` / `evidence.notes` (entities), to describe the period |

These statuses apply to both records and individual evidence entries. Validation
rejects a `verified` record whose evidence is only `reported`, `unverified`,
`disputed` or `historical`, and warns when a `reported` record is backed only by
`verified` evidence so contributors can review the status.

## Dataset file format

Use the wrapper defined in `schemas/dataset.json` for files placed in `data/`:

```json
{
  "schema_version": "0.1",
  "dataset_type": "<entities, relationships or evidence>",
  "metadata": {
    "title": "<dataset title>",
    "description": "<optional description>",
    "publisher": "<organisation compiling this dataset file>",
    "retrieved_on": "<YYYY-MM-DD>",
    "sources": [
      {
        "source_title": "<source title>",
        "source_url": "<public HTTP(S) URL; HTTPS preferred>",
        "publishing_organisation": "<publisher>",
        "publication_date": "<YYYY-MM-DD, if available>",
        "retrieval_date": "<YYYY-MM-DD>",
        "evidence_type": "<one of the evidence types>",
        "verification_status": "<one of the five statuses>",
        "notes": "<optional reference or caveat>"
      }
    ]
  },
  "records": []
}
```

`metadata.sources` documents dataset-level provenance. Each entry in `records`
still carries its own `evidence` array. The CLI also accepts a bare JSON array
of records or a single record object for convenience during contribution, but
files committed to `data/` should use the wrapper.

For future state-wise expansion, name files `<state-or-scope>-<kind>.json`, for
example `maharashtra-fpo.json` or `national-apmc.json`, inside the matching
`data/entities/` or `data/relationships/` directory.

## Validation error codes

| Code | Severity | Meaning |
| --- | --- | --- |
| `ENTITY_SCHEMA_ERROR`, `RELATIONSHIP_SCHEMA_ERROR`, `EVIDENCE_SCHEMA_ERROR`, `DATASET_SCHEMA_ERROR`, `DATASET_SOURCE_SCHEMA_ERROR` | Error | JSON Schema violation; location includes a JSONPath-like field |
| `ENTITY_ID_TYPE_MISMATCH` | Error | ID middle segment differs from `entity_type` |
| `LOCATION_UNVERIFIED` | Error | Coordinates present without `location.verified: true` |
| `EVIDENCE_CONFLICT` | Error | `verified` record lacks `verified` evidence |
| `EVIDENCE_DATE`, `DATE_FUTURE` | Error | Future retrieval date, publication after retrieval or future `date_last_verified` |
| `DUPLICATE_ENTITY_ID`, `DUPLICATE_RELATIONSHIP_ID`, `DUPLICATE_EVIDENCE_ID` | Error | Same identifier used more than once |
| `MISSING_ENTITY_REFERENCE` | Error | Relationship endpoint not found in the entity registry |
| `MISSING_EVIDENCE_REFERENCE` | Error | `evidence_refs` entry not found in the standalone evidence registry |
| `SELF_RELATIONSHIP` | Error | Source and target entities are identical |
| `DATE_ORDER` | Error | Relationship `start_date` after `end_date` |
| `INVALID_DATASET_TYPE`, `INVALID_JSON_STRUCTURE`, `INVALID_RECORD_TYPE`, `UNKNOWN_RECORD_KIND` | Error | Input could not be classified or parsed as records |
| `EVIDENCE_REVIEW`, `DISPUTE_UNEXPLAINED`, `MISSING_STATE`, `DATASET_PROVENANCE`, `DUPLICATE_CLAIM`, `EMPTY_FILE` | Warning | Editorial review recommended (fails only with `--strict`) |
