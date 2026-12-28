"""Tests for the JSON Schema definitions themselves."""

from __future__ import annotations

from jsonschema import Draft202012Validator

from iri import models
from iri.loader import build_registry, load_schema_documents, local_pointer_exists


def test_all_schemas_are_valid_against_metaschema():
    documents = load_schema_documents()
    assert len(documents) == 5
    for uri, document in documents.items():
        Draft202012Validator.check_schema(document)
        assert document["$id"] == uri


def test_all_schema_refs_resolve_offline():
    registry = build_registry()
    documents = load_schema_documents()

    def find_refs(node):
        if isinstance(node, dict):
            if isinstance(node.get("$ref"), str):
                yield node["$ref"]
            for value in node.values():
                yield from find_refs(value)
        elif isinstance(node, list):
            for item in node:
                yield from find_refs(item)

    refs = [ref for doc in documents.values() for ref in find_refs(doc)]
    assert refs
    for ref in refs:
        base, _, fragment = ref.partition("#")
        if base:
            resource = registry.get(base)
            assert resource is not None
            if fragment:
                assert local_pointer_exists(resource.contents, fragment)
        else:
            assert local_pointer_exists(documents[models.SCHEMA_URIS["common"]], fragment) or any(
                local_pointer_exists(doc, fragment) for doc in documents.values()
            )


def test_model_constants_match_schema_enums():
    documents = load_schema_documents()
    entity = documents[models.SCHEMA_URIS["entity"]]
    relationship = documents[models.SCHEMA_URIS["relationship"]]
    common = documents[models.SCHEMA_URIS["common"]]["$defs"]

    assert tuple(entity["properties"]["entity_type"]["enum"]) == models.ENTITY_TYPES
    assert tuple(relationship["properties"]["relationship_type"]["enum"]) == models.RELATIONSHIP_TYPES
    assert tuple(common["verification_status"]["enum"]) == models.VERIFICATION_STATUSES
    assert tuple(common["evidence_type"]["enum"]) == models.EVIDENCE_TYPES
    assert tuple(common["indian_state"]["enum"]) == models.INDIAN_STATES
    assert common["iri_entity_id"]["pattern"] == models.ENTITY_ID_PATTERN
    assert common["iri_relationship_id"]["pattern"] == models.RELATIONSHIP_ID_PATTERN
    assert common["iri_evidence_id"]["pattern"] == models.EVIDENCE_ID_PATTERN
    assert "evidence" in models.SCHEMA_URIS
