"""Vocabularies and identifier rules for the Project 700 data standard.

These constants mirror ``schemas/common.json``, ``schemas/entity.json`` and
``schemas/relationship.json``. The schemas remain the authoritative definition;
these names are provided for readable validation messages and programmatic use.
"""

from __future__ import annotations

import re

SCHEMA_VERSION = "0.1"

ENTITY_ID_PATTERN = r"^iri:[a-z][a-z0-9_]*:[A-Za-z0-9][A-Za-z0-9_-]{2,63}$"
RELATIONSHIP_ID_PATTERN = r"^iri:rel:[A-Za-z0-9][A-Za-z0-9_-]{2,63}$"
EVIDENCE_ID_PATTERN = r"^iri:ev:[A-Za-z0-9][A-Za-z0-9_-]{2,63}$"
ENTITY_ID_RE = re.compile(ENTITY_ID_PATTERN)
RELATIONSHIP_ID_RE = re.compile(RELATIONSHIP_ID_PATTERN)
EVIDENCE_ID_RE = re.compile(EVIDENCE_ID_PATTERN)

ENTITY_TYPES = (
    "fpo",
    "apmc",
    "mandi",
    "cooperative",
    "manufacturer",
    "brand",
    "distributor",
    "wholesaler",
    "retailer",
    "warehouse",
    "logistics_provider",
    "institutional_buyer",
)

RELATIONSHIP_TYPES = (
    "supplies",
    "purchases_from",
    "distributes_for",
    "manufactures_for",
    "stores_for",
    "transports_for",
    "procures_from",
)

VERIFICATION_STATUSES = (
    "verified",
    "reported",
    "unverified",
    "disputed",
    "historical",
)

EVIDENCE_TYPES = (
    "official_registry",
    "official_document",
    "official_website",
    "trade_directory",
    "news_report",
    "research_publication",
    "field_survey",
    "secondary_dataset",
    "other",
)

INDIAN_STATES = (
    "Andhra Pradesh",
    "Arunachal Pradesh",
    "Assam",
    "Bihar",
    "Chhattisgarh",
    "Goa",
    "Gujarat",
    "Haryana",
    "Himachal Pradesh",
    "Jharkhand",
    "Karnataka",
    "Kerala",
    "Madhya Pradesh",
    "Maharashtra",
    "Manipur",
    "Meghalaya",
    "Mizoram",
    "Nagaland",
    "Odisha",
    "Punjab",
    "Rajasthan",
    "Sikkim",
    "Tamil Nadu",
    "Telangana",
    "Tripura",
    "Uttar Pradesh",
    "Uttarakhand",
    "West Bengal",
    "Andaman and Nicobar Islands",
    "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi",
    "Jammu and Kashmir",
    "Ladakh",
    "Lakshadweep",
    "Puducherry",
)

SCHEMA_URIS = {
    "common": "urn:iri:schemas:common:v0.1",
    "entity": "urn:iri:schemas:entity:v0.1",
    "relationship": "urn:iri:schemas:relationship:v0.1",
    "evidence": "urn:iri:schemas:evidence:v0.1",
    "dataset": "urn:iri:schemas:dataset:v0.1",
}
