"""Business rules applied on top of FHIR schema validation.

Each rule is a function taking the raw resource dict and returning a list of
(severity, path, message) tuples. Register rules per resource type in RULES.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Callable, Dict, List, Tuple

RuleResult = Tuple[str, str, str]  # (severity, path, message)
Rule = Callable[[dict], List[RuleResult]]

ERROR, WARNING = "error", "warning"
DATE_RE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")


def _parse_date(value: str):
    try:
        parts = [int(p) for p in value.split("T")[0].split("-")]
        return date(*(parts + [1] * (3 - len(parts))))
    except Exception:
        return None


def patient_rules(r: dict) -> List[RuleResult]:
    out: List[RuleResult] = []
    if not r.get("identifier"):
        out.append((WARNING, "Patient.identifier", "Patient has no identifier (e.g. MRN)."))
    names = r.get("name") or []
    if not names:
        out.append((ERROR, "Patient.name", "Patient must have at least one name."))
    for i, n in enumerate(names):
        if not n.get("family"):
            out.append((WARNING, f"Patient.name[{i}].family", "Family name is missing."))
        if not n.get("given"):
            out.append((WARNING, f"Patient.name[{i}].given", "Given name is missing."))
    bd = r.get("birthDate")
    if bd:
        d = _parse_date(bd)
        if d and d > date.today():
            out.append((ERROR, "Patient.birthDate", "Birth date is in the future."))
        elif d and (date.today().year - d.year) > 120:
            out.append((WARNING, "Patient.birthDate", "Patient age exceeds 120 years."))
    else:
        out.append((WARNING, "Patient.birthDate", "Birth date is missing."))
    if not r.get("gender"):
        out.append((WARNING, "Patient.gender", "Gender is missing."))
    if r.get("deceasedBoolean") is False and r.get("deceasedDateTime"):
        out.append((ERROR, "Patient.deceased[x]", "Conflicting deceased information."))
    return out


def observation_rules(r: dict) -> List[RuleResult]:
    out: List[RuleResult] = []
    if not r.get("subject"):
        out.append((ERROR, "Observation.subject", "Observation must reference a subject."))
    codings = (r.get("code") or {}).get("coding") or []
    if not any(c.get("system") and c.get("code") for c in codings):
        out.append((WARNING, "Observation.code.coding", "Code should include system and code (e.g. LOINC)."))
    vq = r.get("valueQuantity")
    if vq is not None:
        if vq.get("value") is None:
            out.append((ERROR, "Observation.valueQuantity.value", "Quantity has no value."))
        if not vq.get("unit") and not vq.get("code"):
            out.append((WARNING, "Observation.valueQuantity.unit", "Quantity has no unit."))
    if r.get("status") == "final" and not any(
        k in r for k in ("valueQuantity", "valueString", "valueCodeableConcept",
                         "valueBoolean", "valueInteger", "component", "dataAbsentReason")
    ):
        out.append((ERROR, "Observation.value[x]", "Final observation has no value."))
    if not (r.get("effectiveDateTime") or r.get("effectivePeriod")):
        out.append((WARNING, "Observation.effective[x]", "Effective date/time is missing."))
    return out


def encounter_rules(r: dict) -> List[RuleResult]:
    out: List[RuleResult] = []
    if not r.get("subject"):
        out.append((ERROR, "Encounter.subject", "Encounter must reference a patient."))
    p = r.get("period") or {}
    s, e = _parse_date(p.get("start", "") or ""), _parse_date(p.get("end", "") or "")
    if s and e and e < s:
        out.append((ERROR, "Encounter.period", "Period end is before start."))
    return out


def condition_rules(r: dict) -> List[RuleResult]:
    out: List[RuleResult] = []
    if not r.get("subject"):
        out.append((ERROR, "Condition.subject", "Condition must reference a patient."))
    if not (r.get("code") or {}).get("coding"):
        out.append((WARNING, "Condition.code", "Condition has no coded diagnosis."))
    return out


RULES: Dict[str, List[Rule]] = {
    "Patient": [patient_rules],
    "Observation": [observation_rules],
    "Encounter": [encounter_rules],
    "Condition": [condition_rules],
}
