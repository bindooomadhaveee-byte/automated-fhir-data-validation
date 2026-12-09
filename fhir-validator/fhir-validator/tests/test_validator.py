import json
from pathlib import Path

from fhir_validator import FHIRValidator

SAMPLES = Path(__file__).parent.parent / "sample_data"
v = FHIRValidator()


def test_valid_patient():
    r = v.validate_file(SAMPLES / "valid_patient.json")[0]
    assert r.valid and not r.issues


def test_invalid_patient_has_schema_and_rule_errors():
    r = v.validate_file(SAMPLES / "invalid_patient.json")[0]
    assert not r.valid
    sources = {i.source for i in r.issues}
    assert {"schema", "rule"} <= sources


def test_missing_resource_type():
    r = v.validate_resource({"id": "1"})
    assert not r.valid


def test_unknown_resource_type():
    r = v.validate_resource({"resourceType": "Banana"})
    assert not r.valid


def test_bundle_entries_validated():
    results = v.validate_file(SAMPLES / "bundle.json")
    assert len(results) == 5  # bundle + 4 entries
    assert results[1].valid
    assert not results[3].valid
    assert not results[4].valid


def test_bad_json(tmp_path):
    f = tmp_path / "bad.json"
    f.write_text("{not json")
    assert not v.validate_file(f)[0].valid


def test_directory():
    assert len(v.validate_directory(SAMPLES)) >= 7
