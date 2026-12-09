# Automated FHIR Data Validation

A simple Python tool that automatically validates HL7 FHIR (R4B) JSON data in two layers:

1. **Schema validation** – structure, data types and cardinality using the `fhir.resources` models.
2. **Business rules** – extra data-quality checks (`fhir_validator/rules.py`), e.g. future birth dates,
   observations without subject/value, encounters ending before they start.

Supports single resources, Bundles (each entry is validated), and whole directories.
Includes console, JSON and HTML reports, plus a `--watch` mode that re-validates when files change.

## Setup
```bash
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Usage
```bash
python -m fhir_validator.cli sample_data
python -m fhir_validator.cli sample_data --json report.json --html report.html
python -m fhir_validator.cli sample_data --watch          # automatic re-validation
```
Exit code is `0` if all resources are valid, `1` if any have errors (useful in CI/CD pipelines).

## Use as a library
```python
from fhir_validator import FHIRValidator
result = FHIRValidator().validate_resource({"resourceType": "Patient", "birthDate": "2090-01-01"})
print(result.valid, [i.message for i in result.issues])
```

## Add your own rule
In `fhir_validator/rules.py` write a function `(resource: dict) -> [(severity, path, message)]`
and register it in `RULES["ResourceType"]`.

## Tests
```bash
pytest
```

## Structure
```
fhir_validator/  validator.py  rules.py  report.py  cli.py
sample_data/     valid / invalid patient, mixed bundle
tests/           pytest suite
```
