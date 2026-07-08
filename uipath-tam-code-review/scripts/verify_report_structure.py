#!/usr/bin/env python3
import argparse
import csv
import json
import re
import sys
from pathlib import Path

from docx import Document


CORE_HEADINGS = [
    "1 Introduction",
    "2 Code Review Process Description",
    "3 Detailed Results",
    "3.1 Workflow Design",
    "3.2 UI Automation",
    "3.3 Project Organization",
    "4 Remediation Roadmap",
    "5 Summary",
]
NON_DETAILED_TABLE_TITLES = {
    "Template Revision History",
    "Field",
    "Prerequisite",
    "Area",
    "Severity",
    "Metric",
    "Evidence",
    "Metric Area",
    "Project",
}
FINDING_ID_RE = re.compile(r"\b(?:[A-Z]{2,3}-[A-Z0-9]{2,8}-\d{2,}|[A-Z][A-Z0-9]{1,10}-\d{2,})\b")


def normalized(text):
    return " ".join(str(text).split()).strip()


def doc_headings(doc):
    headings = []
    for para in doc.paragraphs:
        text = normalized(para.text)
        if not text:
            continue
        style = para.style.name if para.style else ""
        if "Heading" in style or text in CORE_HEADINGS:
            headings.append(text)
    return headings


def category_tables(doc):
    categories = []
    for table in doc.tables:
        if not table.rows or len(table.rows) < 6:
            continue
        first_row = [normalized(cell.text) for cell in table.rows[0].cells]
        if first_row and len(set(first_row)) == 1:
            title = first_row[0]
            if title and title not in {"Template Revision History"}:
                categories.append(title)
    return categories


def roadmap_present(doc):
    for table in doc.tables:
        if not table.rows:
            continue
        header = [normalized(cell.text) for cell in table.rows[0].cells]
        if header[:5] == ["Priority", "Severity", "Finding", "Recommended Action", "Detailed Results Reference / Finding ID"]:
            return True
    return False


def category_table_map(doc):
    mapping = {}
    for table in doc.tables:
        if not table.rows or len(table.rows) < 6:
            continue
        first_row = [normalized(cell.text) for cell in table.rows[0].cells]
        if first_row and len(set(first_row)) == 1:
            title = first_row[0]
            if title and title not in {"Template Revision History"}:
                mapping[title] = table
    return mapping


def detailed_category_table_map(doc):
    return {
        title: table
        for title, table in category_table_map(doc).items()
        if title not in NON_DETAILED_TABLE_TITLES
    }


def extract_finding_id(value):
    match = FINDING_ID_RE.search(normalized(value))
    return match.group(0) if match else ""


def report_finding_categories(doc):
    by_id = {}
    for category, table in detailed_category_table_map(doc).items():
        for row in table.rows[7:]:
            if not row.cells:
                continue
            finding_id = extract_finding_id(row.cells[0].text)
            if not finding_id:
                continue
            row_text = " ".join(normalized(cell.text) for cell in row.cells).lower()
            if "no reportable finding" in row_text or "no finding identified" in row_text:
                continue
            by_id.setdefault(finding_id, set()).add(category)
    return by_id


def table_has_finding(table):
    for row in table.rows[7:]:
        cells = [normalized(cell.text) for cell in row.cells]
        if not any(cells):
            continue
        first = cells[0].strip()
        row_text = " ".join(cells).lower()
        if first and first.lower() not in {"n/a", "na", "none"} and first.lower() != "finding id":
            return True
        if "no reportable finding" not in row_text and "no finding identified" not in row_text and first.lower() not in {"n/a", "na", "none"}:
            return True
    return False


def table_marked_clean(table):
    for row in table.rows[7:]:
        row_text = " ".join(normalized(cell.text) for cell in row.cells).lower()
        first = normalized(row.cells[0].text).lower() if row.cells else ""
        if first in {"n/a", "na", "none"} or "no reportable finding" in row_text or "no finding identified" in row_text:
            return True
    return False


def evidence_path_list(evidence_paths):
    if not evidence_paths:
        return []
    if isinstance(evidence_paths, (list, tuple, set)):
        return [Path(path) for path in evidence_paths if path]
    return [Path(evidence_paths)]


def read_evidence_rows(evidence_paths):
    paths = evidence_path_list(evidence_paths)
    if not paths:
        return []
    rows = []
    for path in paths:
        with Path(path).open(newline="", encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                row.setdefault("__evidence_source", str(path))
                rows.append(row)
    return rows


def row_categories(row):
    return [
        category.strip()
        for category in row.get("template_categories", "").split(";")
        if category.strip()
    ]


def unresolved_evidence_categories(evidence_paths):
    if not evidence_path_list(evidence_paths):
        return {}
    clean_dispositions = {
        "no issue after inspection",
        "duplicate",
        "duplicate of another occurrence",
        "not applicable",
        "not applicable with reason",
    }
    counts = {}
    for row in read_evidence_rows(evidence_paths):
        disposition = normalized(row.get("disposition", "")).lower()
        if disposition in clean_dispositions:
            continue
        for category in row_categories(row):
            counts[category] = counts.get(category, 0) + 1
    return counts


def unresolved_dispositions(evidence_paths):
    unresolved = []
    if not evidence_path_list(evidence_paths):
        return unresolved
    for row in read_evidence_rows(evidence_paths):
        if not row_categories(row):
            continue
        disposition = normalized(row.get("disposition", ""))
        finding_or_reason = normalized(row.get("finding_id_or_reason", ""))
        if not disposition and not finding_or_reason:
            unresolved.append(
                {
                    "check": row.get("check", ""),
                    "template_categories": row.get("template_categories", ""),
                    "path": row.get("path", ""),
                    "line": row.get("line", ""),
                }
            )
    return unresolved


def evidence_conflicts(report_doc, evidence_paths):
    conflicts = []
    if not evidence_path_list(evidence_paths):
        return conflicts
    tables = category_table_map(report_doc)
    for category, count in sorted(unresolved_evidence_categories(evidence_paths).items()):
        table = tables.get(category)
        if table is None:
            continue
        if table_marked_clean(table) and not table_has_finding(table):
            conflicts.append(
                {
                    "category": category,
                    "unresolved_evidence_rows": count,
                    "issue": "Report category is marked clean while mapped evidence rows are unresolved.",
                }
            )
    return conflicts


def granularity_conflicts(report_doc, evidence_paths=None, max_categories_per_finding=2, max_checks_per_finding=3):
    conflicts = []
    for finding_id, categories in sorted(report_finding_categories(report_doc).items()):
        if len(categories) > max_categories_per_finding:
            conflicts.append(
                {
                    "finding_id": finding_id,
                    "issue": "Finding ID appears in too many detailed-result categories.",
                    "category_count": len(categories),
                    "categories": sorted(categories),
                }
            )

    if evidence_path_list(evidence_paths):
        checks_by_id = {}
        for row in read_evidence_rows(evidence_paths):
            finding_id = extract_finding_id(row.get("finding_id_or_reason", ""))
            if not finding_id:
                finding_id = extract_finding_id(row.get("disposition", ""))
            if not finding_id:
                continue
            check = normalized(row.get("check", "") or row.get("evidence_group", "") or row.get("message", ""))
            if check:
                checks_by_id.setdefault(finding_id, set()).add(check)
        for finding_id, checks in sorted(checks_by_id.items()):
            if len(checks) > max_checks_per_finding:
                conflicts.append(
                    {
                        "finding_id": finding_id,
                        "issue": "Finding ID maps to too many distinct evidence checks.",
                        "check_count": len(checks),
                        "checks": sorted(checks),
                    }
                )
    return conflicts


def summarize_unresolved(rows, limit=15):
    counts = {}
    for row in rows:
        key = f"{row['check']} -> {row['template_categories']}"
        counts[key] = counts.get(key, 0) + 1
    return [
        {"check_and_categories": key, "unresolved_rows": count}
        for key, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]
    ]


def report_structure(
    report_path,
    template_path,
    evidence_paths=None,
    require_dispositions=False,
    check_granularity=False,
    max_categories_per_finding=2,
    max_checks_per_finding=3,
):
    report = Document(str(report_path))
    template = Document(str(template_path))

    report_headings = doc_headings(report)
    report_categories = category_tables(report)
    template_categories = category_tables(template)

    missing_headings = [heading for heading in CORE_HEADINGS if heading not in report_headings]
    missing_categories = [category for category in template_categories if category not in report_categories]
    conflicts = evidence_conflicts(report, evidence_paths)
    unresolved_rows = unresolved_dispositions(evidence_paths) if require_dispositions else []
    granularity = (
        granularity_conflicts(report, evidence_paths, max_categories_per_finding, max_checks_per_finding)
        if check_granularity
        else []
    )
    evidence_paths_normalized = [str(Path(path).resolve()) for path in evidence_path_list(evidence_paths)]

    return {
        "report": str(report_path),
        "template": str(template_path),
        "evidence": evidence_paths_normalized[0] if evidence_paths_normalized else "",
        "evidence_paths": evidence_paths_normalized,
        "passed": not missing_headings and not missing_categories and roadmap_present(report) and not conflicts and not unresolved_rows and not granularity,
        "report_table_count": len(report.tables),
        "template_table_count": len(template.tables),
        "report_category_count": len(report_categories),
        "template_category_count": len(template_categories),
        "missing_core_headings": missing_headings,
        "missing_category_tables": missing_categories,
        "evidence_conflicts": conflicts,
        "granularity_conflicts": granularity,
        "check_granularity": check_granularity,
        "max_categories_per_finding": max_categories_per_finding,
        "max_checks_per_finding": max_checks_per_finding,
        "require_dispositions": require_dispositions,
        "unresolved_disposition_rows": len(unresolved_rows),
        "unresolved_disposition_summary": summarize_unresolved(unresolved_rows),
        "roadmap_table_present": roadmap_present(report),
    }


def main():
    ap = argparse.ArgumentParser(description="Verify that a generated UiPath code review report preserves the required DOCX template structure.")
    ap.add_argument("report", help="Generated report DOCX")
    ap.add_argument("--template", required=True, help="Template DOCX used as the structure contract")
    ap.add_argument("--evidence", help="Optional uipath_review_disposition_register.csv with template_categories for N/A conflict checks")
    ap.add_argument("--analyzer-evidence", action="append", default=[], help="Optional Workflow Analyzer disposition register CSV. May be supplied more than once.")
    ap.add_argument("--require-dispositions", action="store_true", help="Fail when mapped evidence rows have no disposition or finding/reason")
    ap.add_argument("--check-granularity", action="store_true", help="Fail when finding IDs are reused across too many categories or evidence checks")
    ap.add_argument("--max-categories-per-finding", type=int, default=2, help="Maximum detailed-result categories a finding ID may appear in before flagging granularity")
    ap.add_argument("--max-checks-per-finding", type=int, default=3, help="Maximum distinct evidence checks a finding ID may map to before flagging granularity")
    ap.add_argument("--json", action="store_true", help="Emit JSON only")
    args = ap.parse_args()

    evidence_paths = []
    if args.evidence:
        evidence_paths.append(Path(args.evidence).resolve())
    evidence_paths.extend(Path(path).resolve() for path in args.analyzer_evidence)
    result = report_structure(
        Path(args.report).resolve(),
        Path(args.template).resolve(),
        evidence_paths,
        args.require_dispositions,
        args.check_granularity,
        args.max_categories_per_finding,
        args.max_checks_per_finding,
    )
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Report: {result['report']}")
        print(f"Template: {result['template']}")
        print(f"Passed: {result['passed']}")
        print(f"Tables: report {result['report_table_count']} / template {result['template_table_count']}")
        print(f"Category tables: report {result['report_category_count']} / template {result['template_category_count']}")
        print(f"Roadmap table present: {result['roadmap_table_present']}")
        if result["evidence_paths"]:
            print("Evidence:")
            for evidence_path in result["evidence_paths"]:
                print(f"  - {evidence_path}")
        if result["require_dispositions"]:
            print(f"Unresolved disposition rows: {result['unresolved_disposition_rows']}")
        if result["check_granularity"]:
            print(
                "Granularity thresholds: "
                f"{result['max_categories_per_finding']} categories/finding, "
                f"{result['max_checks_per_finding']} checks/finding"
            )
        if result["missing_core_headings"]:
            print("Missing core headings:")
            for heading in result["missing_core_headings"]:
                print(f"  - {heading}")
        if result["missing_category_tables"]:
            print("Missing category tables:")
            for category in result["missing_category_tables"]:
                print(f"  - {category}")
        if result["evidence_conflicts"]:
            print("Evidence/category conflicts:")
            for conflict in result["evidence_conflicts"]:
                print(f"  - {conflict['category']}: {conflict['unresolved_evidence_rows']} unresolved mapped rows")
        if result["unresolved_disposition_summary"]:
            print("Unresolved disposition summary:")
            for item in result["unresolved_disposition_summary"]:
                print(f"  - {item['check_and_categories']}: {item['unresolved_rows']}")
        if result["granularity_conflicts"]:
            print("Finding granularity conflicts:")
            for conflict in result["granularity_conflicts"]:
                if "categories" in conflict:
                    print(f"  - {conflict['finding_id']}: {conflict['category_count']} categories ({'; '.join(conflict['categories'])})")
                if "checks" in conflict:
                    print(f"  - {conflict['finding_id']}: {conflict['check_count']} checks ({'; '.join(conflict['checks'])})")

    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
