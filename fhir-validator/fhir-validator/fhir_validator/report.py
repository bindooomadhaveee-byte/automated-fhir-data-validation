"""Report generation: console summary, JSON, HTML."""
from __future__ import annotations

import html
import json
from datetime import datetime
from typing import List

from .validator import ValidationResult


def summary(results: List[ValidationResult]) -> dict:
    return {
        "total": len(results),
        "valid": sum(r.valid for r in results),
        "invalid": sum(not r.valid for r in results),
        "errors": sum(len(r.errors) for r in results),
        "warnings": sum(len(r.warnings) for r in results),
    }


def to_console(results: List[ValidationResult]) -> str:
    lines = []
    for r in results:
        mark = "PASS" if r.valid else "FAIL"
        lines.append(f"[{mark}] {r.source} ({r.resource_type} {r.resource_id})".rstrip())
        for i in r.issues:
            lines.append(f"    {i.severity.upper():7} {i.path}: {i.message}")
    s = summary(results)
    lines.append("")
    lines.append(f"Total: {s['total']} | Valid: {s['valid']} | Invalid: {s['invalid']} | "
                 f"Errors: {s['errors']} | Warnings: {s['warnings']}")
    return "\n".join(lines)


def to_json(results: List[ValidationResult]) -> str:
    return json.dumps({"summary": summary(results), "results": [r.to_dict() for r in results]}, indent=2)


def to_html(results: List[ValidationResult]) -> str:
    s = summary(results)
    rows = []
    for r in results:
        cls = "ok" if r.valid else "bad"
        issues = "".join(
            f"<li class='{i.severity}'><b>{i.severity.upper()}</b> "
            f"<code>{html.escape(i.path)}</code> {html.escape(i.message)}</li>"
            for i in r.issues
        ) or "<li>No issues</li>"
        rows.append(
            f"<tr class='{cls}'><td>{html.escape(r.source)}</td><td>{html.escape(r.resource_type)}</td>"
            f"<td>{'PASS' if r.valid else 'FAIL'}</td><td><ul>{issues}</ul></td></tr>"
        )
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>FHIR Validation Report</title>
<style>body{{font-family:sans-serif;margin:2rem}}table{{border-collapse:collapse;width:100%}}
td,th{{border:1px solid #ccc;padding:6px;vertical-align:top}}tr.ok td:nth-child(3){{color:green}}
tr.bad td:nth-child(3){{color:#c00}}li.error{{color:#c00}}li.warning{{color:#b36b00}}ul{{margin:0;padding-left:1rem}}</style></head>
<body><h1>FHIR Validation Report</h1><p>Generated {datetime.now():%Y-%m-%d %H:%M:%S}</p>
<p>Total <b>{s['total']}</b> | Valid <b>{s['valid']}</b> | Invalid <b>{s['invalid']}</b> |
Errors <b>{s['errors']}</b> | Warnings <b>{s['warnings']}</b></p>
<table><tr><th>Source</th><th>Type</th><th>Status</th><th>Issues</th></tr>{''.join(rows)}</table></body></html>"""
