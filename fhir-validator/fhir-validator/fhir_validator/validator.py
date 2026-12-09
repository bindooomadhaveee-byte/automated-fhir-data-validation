"""Core validation engine: FHIR R4B schema validation + business rules."""
from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Union

from pydantic import ValidationError
from fhir.resources.R4B import get_fhir_model_class

from .rules import RULES, ERROR, WARNING


@dataclass
class Issue:
    severity: str  # error | warning
    source: str    # schema | rule | parse
    path: str
    message: str


@dataclass
class ValidationResult:
    source: str
    resource_type: str = "unknown"
    resource_id: str = ""
    issues: List[Issue] = field(default_factory=list)

    @property
    def errors(self) -> List[Issue]:
        return [i for i in self.issues if i.severity == ERROR]

    @property
    def warnings(self) -> List[Issue]:
        return [i for i in self.issues if i.severity == WARNING]

    @property
    def valid(self) -> bool:
        return not self.errors

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["valid"] = self.valid
        return d


class FHIRValidator:
    """Validate FHIR resources (single resources or Bundles)."""

    def validate_resource(self, data: dict, source: str = "<memory>") -> ValidationResult:
        res = ValidationResult(source=source)
        if not isinstance(data, dict) or "resourceType" not in data:
            res.issues.append(Issue(ERROR, "schema", "resourceType", "Missing 'resourceType'."))
            return res

        rtype = data["resourceType"]
        res.resource_type, res.resource_id = rtype, str(data.get("id", ""))

        try:
            model = get_fhir_model_class(rtype)
        except Exception:
            res.issues.append(Issue(ERROR, "schema", "resourceType", f"Unknown resource type '{rtype}'."))
            return res

        try:
            model.model_validate(data)
        except ValidationError as exc:
            for err in exc.errors():
                loc = ".".join(str(p) for p in err["loc"])
                res.issues.append(Issue(ERROR, "schema", f"{rtype}.{loc}" if loc else rtype, err["msg"]))
        except Exception as exc:  # library-internal failures (e.g. unknown nested type)
            res.issues.append(Issue(ERROR, "schema", rtype, f"Schema validation failed: {exc}"))

        for rule in RULES.get(rtype, []):
            for sev, path, msg in rule(data):
                res.issues.append(Issue(sev, "rule", path, msg))
        return res

    def validate_bundle(self, bundle: dict, source: str = "<memory>") -> List[ValidationResult]:
        # Validate the Bundle envelope alone; entries are validated individually below.
        envelope = {k: v for k, v in bundle.items() if k != "entry"}
        results = [self.validate_resource(envelope, source)]
        for i, entry in enumerate(bundle.get("entry", []) or []):
            r = entry.get("resource")
            label = f"{source}#entry[{i}]"
            if r is None:
                bad = ValidationResult(source=label)
                bad.issues.append(Issue(ERROR, "schema", f"Bundle.entry[{i}].resource", "Entry has no resource."))
                results.append(bad)
            else:
                results.append(self.validate_resource(r, label))
        return results

    def validate_file(self, path: Union[str, Path]) -> List[ValidationResult]:
        path = Path(path)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            res = ValidationResult(source=str(path))
            res.issues.append(Issue(ERROR, "parse", "", f"Cannot read JSON: {exc}"))
            return [res]
        if isinstance(data, dict) and data.get("resourceType") == "Bundle":
            return self.validate_bundle(data, str(path))
        return [self.validate_resource(data, str(path))]

    def validate_directory(self, directory: Union[str, Path]) -> List[ValidationResult]:
        results: List[ValidationResult] = []
        for p in sorted(Path(directory).rglob("*.json")):
            results.extend(self.validate_file(p))
        return results
