#!/usr/bin/env python3
"""Map UiPath Workflow Analyzer rows to report categories and severity.

Input is a CSV produced from UiPath analyzer/build output with at least:
project, source, severity, message. Optional columns: area, scope, rule.

The script emits:
- workflow_analyzer_disposition_register.csv: row-level mapped evidence.
- workflow_analyzer_group_summary.csv: grouped remediation/reporting summary.

The output is an internal evidence artifact. Customer-facing reports should
summarize grouped rows using the reporting-standard evidence presentation rules.
"""

from __future__ import annotations

import argparse
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path


FIELDNAMES = [
    "row_number",
    "project",
    "source",
    "analyzer_severity",
    "area",
    "scope",
    "rule",
    "message",
    "template_categories",
    "status",
    "suggested_finding_id",
    "finding_title",
    "calibrated_severity",
    "severity_model_reason",
    "evidence_group",
    "recommendation",
    "validation",
    "disposition",
    "finding_id_or_reason",
]

SUMMARY_FIELDS = [
    "suggested_finding_id",
    "finding_title",
    "template_categories",
    "calibrated_severity",
    "occurrences",
    "projects",
    "evidence_group_counts",
    "representative_examples",
    "recommendation",
    "validation",
    "severity_model_reason",
]


def norm(value: str | None) -> str:
    return " ".join((value or "").split())


def severity_rank(value: str) -> int:
    return {"Info": 0, "Low": 1, "Medium": 2, "High": 3, "Critical": 4}.get(value, 0)


def classify(row: dict[str, str]) -> dict[str, str]:
    msg = norm(row.get("message", ""))
    analyzer_severity = norm(row.get("severity", ""))
    rule = norm(row.get("rule", ""))
    lower = msg.lower()

    if analyzer_severity.upper() == "ERROR" or rule in {"ST-SEC-008", "ST-SEC-009"}:
        if "securestring" in lower or "credential" in lower or "password" in lower:
            return item(
                "PO-SEC-01",
                "Analyzer security finding blocks clean package confidence",
                "Handling Sensitive Data",
                "Critical",
                "Critical: analyzer security errors block clean validate/build/package confidence unless source inspection proves the affected file is obsolete.",
                "Analyzer security errors",
                "Refactor credential and SecureString handling so sensitive values remain within approved secure scopes.",
                "Re-run Workflow Analyzer/build and confirm zero security analyzer errors.",
            )
        return item(
            "PO-VAL-01",
            "Analyzer error blocks clean validation",
            "Other Suggestions",
            "Critical",
            "Critical: analyzer errors prevent clean package confidence unless proven isolated to obsolete/unreachable code.",
            "Analyzer errors",
            "Resolve the analyzer error or document why the affected artifact is excluded from the release.",
            "Re-run Workflow Analyzer/build and confirm zero analyzer errors.",
        )

    if "default name" in lower:
        return item(
            "WF-ACT-01",
            "Default activity display names reduce traceability",
            "Activity Names",
            "Low",
            "Low: naming/style and supportability cleanup.",
            "Default activity display names",
            "Rename default activity display names to describe the business action, target system, or transaction step.",
            "Re-run Workflow Analyzer and confirm default-name warnings are resolved or accepted.",
        )

    if "display name is defined many times" in lower:
        return item(
            "WF-ACT-02",
            "Duplicate activity display names reduce traceability",
            "Activity Names",
            "Low",
            "Low: naming/style and supportability cleanup.",
            "Duplicate activity display names",
            "Make repeated activity display names unique enough to support troubleshooting and analyzer traceability.",
            "Re-run Workflow Analyzer and confirm duplicate-name warnings are resolved or accepted.",
        )

    if ("doesn't have" in lower and "prefix" in lower) or "does not respect the set pattern" in lower:
        return item(
            "WF-NAM-01",
            "Variable and argument names do not follow naming standards",
            "Variable/Argument Names",
            "Low",
            "Low: naming/style and maintainability cleanup.",
            "Variable and argument naming convention",
            "Rename variables and arguments to the agreed UiPath naming convention, including direction/type prefixes where required.",
            "Re-run Workflow Analyzer and confirm naming-pattern warnings are resolved or accepted.",
        )

    if msg.startswith("Variable ") and " is not used" in msg:
        return item(
            "WF-VAR-01",
            "Unused variables remain in workflows",
            "Unused or Unreferenced Variables and Arguments",
            "Low",
            "Low: cleanup and maintainability improvement.",
            "Unused variables",
            "Remove unused variables or document retained framework placeholders.",
            "Re-run Workflow Analyzer and confirm unused-variable warnings are resolved or accepted.",
        )

    if msg.startswith("Dependency package ") and " is not used" in msg:
        return item(
            "PO-DEP-01",
            "Unused dependencies should be removed or justified",
            "Unused Dependencies",
            "Low",
            "Low: cleanup, package footprint, and patching-surface improvement.",
            "Unused dependencies",
            "Remove unused dependencies or document why the package is required indirectly.",
            "Re-run Workflow Analyzer/build and confirm unused-dependency warnings are resolved or accepted.",
        )

    if "check arguments out is empty" in lower:
        return item(
            "WF-SEQ-01",
            "Empty validation containers should be cleaned up or implemented",
            "Unnecessary Sequences",
            "Low",
            "Low by default: empty validation containers are cleanup unless inspection proves missing validation affects runtime behavior.",
            "Empty validation containers",
            "Delete empty validation containers or implement the intended argument validation.",
            "Re-run Workflow Analyzer and confirm empty-container warnings are resolved or accepted.",
        )

    if "deeply nested" in lower or "too deeply nested" in lower:
        return item(
            "WF-NEST-01",
            "Deeply nested workflow logic increases maintenance risk",
            "Nested if-else",
            "Medium",
            "Medium by default: maintainability and supportability risk; upgrade to High when source inspection confirms a core transaction/status/report workflow or high measured complexity.",
            "Deeply nested activities",
            "Split high-nesting branches into smaller workflows, decision helpers, or coded components with focused tests.",
            "Re-run Workflow Analyzer and confirm nesting warnings are reduced or formally accepted with source-based justification.",
        )

    if "delay activity used" in lower or "fixed delay" in lower:
        return item(
            "UI-SYN-01",
            "Fixed delays should be replaced with state-based synchronization",
            "UI Synchronization",
            "Medium",
            "Medium: timing-based waits can reduce reliability when application response times vary.",
            "Fixed delay usage",
            "Replace fixed delays with Check App State, retry-until-state, or activity-level verification.",
            "Run unattended tests under slow-page conditions and confirm waits are tied to target UI state.",
        )

    if "verify execution" in lower:
        return item(
            "UI-SYN-02",
            "UI actions need execution verification",
            "UI Synchronization",
            "Medium",
            "Medium: missing UI action verification can allow false success or intermittent failures.",
            "Verify Execution warnings",
            "Enable Verify Execution or add equivalent state validation for critical UI actions.",
            "Re-run Workflow Analyzer and UI smoke tests to confirm verification is present.",
        )

    if "selector" in lower or "idx" in lower or "tablerow" in lower:
        return item(
            "UI-SEL-01",
            "Selectors should be stabilized",
            "Selectors",
            "High",
            "High when selector instability can cause wrong clicks or production failures; downgrade only with source-based justification.",
            "Selector reliability warnings",
            "Replace brittle selectors with stable attributes, anchors, descriptors, or state-aware targeting.",
            "Validate selectors against representative target pages and rerun Workflow Analyzer.",
        )

    if " not used in workflow " in lower:
        return item(
            "WF-SEQ-02",
            "Unused workflow activities should be removed",
            "Unused Activities",
            "Low",
            "Low: cleanup and maintainability improvement.",
            "Unused workflow activities",
            "Remove unused activities or document why the activity is intentionally retained.",
            "Re-run Workflow Analyzer and confirm unused-activity warnings are resolved or accepted.",
        )

    return item(
        "PO-ANL-01",
        "Workflow Analyzer warning needs reviewer disposition",
        "Other Suggestions",
        "Low",
        "Low by default: analyzer warning requiring reviewer classification; adjust severity based on source impact.",
        "Other analyzer warnings",
        "Inspect the warning and map it to a more specific remediation finding if the pattern is material.",
        "Re-run Workflow Analyzer and confirm the warning is resolved or explicitly accepted.",
    )


def item(
    suggested_finding_id: str,
    finding_title: str,
    template_categories: str,
    calibrated_severity: str,
    severity_model_reason: str,
    evidence_group: str,
    recommendation: str,
    validation: str,
) -> dict[str, str]:
    return {
        "suggested_finding_id": suggested_finding_id,
        "finding_title": finding_title,
        "template_categories": template_categories,
        "calibrated_severity": calibrated_severity,
        "severity_model_reason": severity_model_reason,
        "evidence_group": evidence_group,
        "recommendation": recommendation,
        "validation": validation,
    }


def example_text(project: str, message: str) -> str:
    text = f"{project}: {message}" if project else message
    return text[:260]


def summarize_scope(count: int, examples: list[str]) -> str:
    if count == 1:
        return examples[0] if examples else ""
    if count <= 5:
        return "; ".join(examples)
    return "; ".join(examples[:5])


def map_rows(rows: list[dict[str, str]], include_build: bool) -> list[dict[str, str]]:
    mapped = []
    for index, row in enumerate(rows, 1):
        source = norm(row.get("source", ""))
        if source == "build" and not include_build:
            continue
        if norm(row.get("severity", "")).upper() not in {"WARN", "WARNING", "ERROR", "ST-SEC-008", "ST-SEC-009"}:
            continue
        classification = classify(row)
        analyzer_severity = norm(row.get("severity", ""))
        status = "candidate"
        disposition = "Included in suggested finding"
        finding_id_or_reason = f"{classification['suggested_finding_id']} - {classification['finding_title']}"
        mapped.append(
            {
                "row_number": str(index),
                "project": norm(row.get("project", "")),
                "source": source,
                "analyzer_severity": analyzer_severity,
                "area": norm(row.get("area", "")),
                "scope": norm(row.get("scope", "")),
                "rule": norm(row.get("rule", "")),
                "message": norm(row.get("message", "")),
                "template_categories": classification["template_categories"],
                "status": status,
                "suggested_finding_id": classification["suggested_finding_id"],
                "finding_title": classification["finding_title"],
                "calibrated_severity": classification["calibrated_severity"],
                "severity_model_reason": classification["severity_model_reason"],
                "evidence_group": classification["evidence_group"],
                "recommendation": classification["recommendation"],
                "validation": classification["validation"],
                "disposition": disposition,
                "finding_id_or_reason": finding_id_or_reason,
            }
        )
    return mapped


def summary_rows(mapped: list[dict[str, str]]) -> list[dict[str, str]]:
    grouped = defaultdict(
        lambda: {
            "count": 0,
            "projects": Counter(),
            "groups": Counter(),
            "categories": set(),
            "examples": [],
            "severity": "Info",
            "recommendation": "",
            "validation": "",
            "severity_reasons": set(),
            "title": "",
        }
    )
    for row in mapped:
        key = row["suggested_finding_id"]
        group = grouped[key]
        group["count"] += 1
        group["projects"][row["project"]] += 1
        group["groups"][row["evidence_group"]] += 1
        group["categories"].add(row["template_categories"])
        group["severity_reasons"].add(row["severity_model_reason"])
        group["title"] = row["finding_title"]
        group["recommendation"] = row["recommendation"]
        group["validation"] = row["validation"]
        if severity_rank(row["calibrated_severity"]) > severity_rank(group["severity"]):
            group["severity"] = row["calibrated_severity"]
        if len(group["examples"]) < 5:
            group["examples"].append(example_text(row["project"], row["message"]))

    output = []
    for finding_id, group in sorted(grouped.items()):
        output.append(
            {
                "suggested_finding_id": finding_id,
                "finding_title": group["title"],
                "template_categories": "; ".join(sorted(group["categories"])),
                "calibrated_severity": group["severity"],
                "occurrences": str(group["count"]),
                "projects": "; ".join(f"{project}: {qty}" for project, qty in sorted(group["projects"].items())),
                "evidence_group_counts": "; ".join(f"{name}: {qty}" for name, qty in sorted(group["groups"].items())),
                "representative_examples": summarize_scope(group["count"], group["examples"]),
                "recommendation": group["recommendation"],
                "validation": group["validation"],
                "severity_model_reason": " ".join(sorted(group["severity_reasons"])),
            }
        )
    return output


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Map UiPath Workflow Analyzer findings to TAM code-review categories.")
    parser.add_argument("input_csv", help="CSV with project, source, severity, rule, and message columns.")
    parser.add_argument("--out", required=True, help="Output directory for mapped analyzer evidence.")
    parser.add_argument("--include-build", action="store_true", help="Include build-source rows in addition to analyze-source rows.")
    args = parser.parse_args()

    input_path = Path(args.input_csv)
    out_dir = Path(args.out)
    rows = read_csv(input_path)
    mapped = map_rows(rows, include_build=args.include_build)
    summary = summary_rows(mapped)

    write_csv(out_dir / "workflow_analyzer_disposition_register.csv", mapped, FIELDNAMES)
    write_csv(out_dir / "workflow_analyzer_group_summary.csv", summary, SUMMARY_FIELDS)

    print(f"Mapped analyzer rows: {len(mapped)}")
    print(f"Grouped findings: {len(summary)}")
    print(f"Disposition register: {out_dir / 'workflow_analyzer_disposition_register.csv'}")
    print(f"Group summary: {out_dir / 'workflow_analyzer_group_summary.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
