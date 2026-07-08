#!/usr/bin/env python3
import argparse
import csv
import html
import json
import os
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

try:
    import openpyxl
except Exception:
    openpyxl = None


GENERATED_DIRS = {
    ".local",
    ".settings",
    ".project",
    ".tmh",
    ".screenshots",
    ".codedworkflows",
    ".objects",
    "bin",
    "obj",
    ".templates",
}
DEPENDENCY_USAGE_SKIP = {
    "UiPath.System.Activities",
    "UiPath.UIAutomation.Activities",
}
METADATA_ELEMENT_NAMES = {
    "AssemblyReference",
    "ExpressionActivityEditor.ExpressionActivityEditor",
    "Literal",
    "Reference",
    "TextExpression.NamespacesForImplementation",
    "TextExpression.ReferencesForImplementation",
    "Variable",
    "ViewStateManager",
    "WorkflowViewState.IdRef",
}

URL_RE = re.compile(r"https?://[^\s\"'<>]+", re.I)
LOCAL_PATH_RE = re.compile(r"(?:[A-Z]:\\Users\\|\\\\|/Users/)", re.I)
DISPLAY_RE = re.compile(r'DisplayName="([^"]+)"')
ARG_RE = re.compile(r'<x:Property\s+Name="([^"]+)"[^>]*', re.I)
TYPE_RE = re.compile(r'(?:x:)?TypeArguments="([^"]+)"', re.I)
DEFAULT_RE = re.compile(r'\bDefault="([^"]*)"', re.I)
NAME_RE_TEMPLATE = r'(?<![A-Za-z0-9_]){name}(?![A-Za-z0-9_])'
IGNORED_XAML_URL_PREFIXES = (
    "http://schemas.microsoft.com/",
    "https://schemas.microsoft.com/",
    "http://schemas.openxmlformats.org/",
    "https://schemas.openxmlformats.org/",
    "http://www.w3.org/",
    "https://www.w3.org/",
    "http://schemas.uipath.com/",
    "https://schemas.uipath.com/",
    "http://www.uipath.com/",
    "https://www.uipath.com/",
)
PREFIX_TYPE_HINTS = {
    "str": "String",
    "int": "Int32",
    "dbl": "Double",
    "dec": "Decimal",
    "bool": "Boolean",
    "bln": "Boolean",
    "dt": "DataTable",
    "dr": "DataRow",
    "lst": "List",
    "list": "List",
    "dic": "Dictionary",
    "dict": "Dictionary",
    "arr": "Array",
    "date": "DateTime",
}
CHECK_TEMPLATE_CATEGORIES = {
    "argument-default-test-value": ["Default Values for the Variables", "Required Arguments or Default Values for the Non-Mandatory Arguments"],
    "argument-default-value": ["Default Values for the Variables", "Required Arguments or Default Values for the Non-Mandatory Arguments"],
    "argument-isrequired": ["Required Arguments or Default Values for the Non-Mandatory Arguments"],
    "argument-name-type-mismatch": ["Variable/Argument Names", "Variable/Argument Data Types"],
    "automation-hub-url": ["Design Consideration"],
    "broad-window-selector": ["Selectors"],
    "browser-url-selector-metadata": ["Hard Coded Values", "Selectors"],
    "commented-out-logic": ["Comments/Annotations", "Unused Activities"],
    "config-business-process-name": ["Use Config File"],
    "config-consecutive-system-exceptions": ["Recovery/Retry"],
    "config-duplicate-key": ["Use Config File", "Accessibility of Config File"],
    "config-test-value": ["Use Config File"],
    "config-workbook-parse": ["Use Config File"],
    "continue-on-error": ["Exception Handling", "Recovery/Retry"],
    "custom-retry-loop": ["Recovery/Retry", "UI Synchronization"],
    "cs-copytodatatable": ["Data manipulation"],
    "cs-datetime-parse": ["Data manipulation"],
    "cs-debug-artifact": ["Hard Coded Values", "Other Suggestions"],
    "cs-disposable-resource": ["Data manipulation", "Exception Handling"],
    "cs-generic-catch": ["Exception Handling"],
    "cs-hardcoded-local-path": ["Hard Coded Values"],
    "cs-hardcoded-url": ["Hard Coded Values"],
    "cs-smtp-auth-roadmap": ["Design Consideration", "Handling Sensitive Data"],
    "data-loop-prefilter": ["Data manipulation"],
    "dependency-usage-review": ["Unused Dependencies"],
    "duplicate-display-name": ["Activity Names"],
    "duplicate-workflowviewstate-idref": ["Project Design", "Other Suggestions"],
    "empty-container": ["Unused Activities", "Unnecessary Sequences"],
    "environment-specific-selector-title": ["Selectors"],
    "entry-point-path": ["Project Design", "Other Suggestions"],
    "external-file-roundtrip": ["Data manipulation", "Project Design"],
    "fixed-delay": ["UI Synchronization"],
    "generated-artifact": ["Other Suggestions"],
    "hardcoded-asset-name": ["Hard Coded Values", "Use Config File"],
    "hardcoded-credential-asset-name": ["Hard Coded Values", "Use Config File", "Handling Sensitive Data"],
    "hardcoded-local-path": ["Hard Coded Values"],
    "hardcoded-url": ["Hard Coded Values"],
    "image-automation": ["Image Automation", "UI Synchronization"],
    "input-argument-assigned": ["Variable/Argument Data Types", "Data manipulation"],
    "invoke-argument-mismatch": ["Variable/Argument Data Types", "Project Design"],
    "library-candidate-review": ["Code reusability", "Project Design"],
    "log-before-throw": ["Detailed Logging"],
    "main-path": ["Project Design", "Other Suggestions"],
    "missing-end-log": ["Detailed Logging"],
    "missing-main-process-annotation": ["Comments/Annotations"],
    "missing-workflow-logs": ["Detailed Logging"],
    "project-json-parse": ["Project Design"],
    "reframework-process-placeholder": ["Template Usage", "Project Design"],
    "retry-scope-incomplete": ["Recovery/Retry", "UI Synchronization"],
    "self-comparison-condition": ["Data manipulation", "Project Design"],
    "smtp-auth-roadmap": ["Design Consideration", "Handling Sensitive Data"],
    "stale-reframework-annotation": ["Comments/Annotations", "Template Usage"],
    "table-row-selector": ["Selectors"],
    "temporary-or-backup-file": ["Unused Flows", "Other Suggestions"],
    "test-debug-artifact": ["Hard Coded Values", "Other Suggestions"],
    "test-workflow": ["Unused Flows", "Other Suggestions"],
    "unattended-user-interaction": ["Background Automation", "Project Design"],
    "unused-argument": ["Unused or Unreferenced Variables and Arguments"],
    "unused-screenshot": ["Unused Screenshots"],
    "unused-variable": ["Unused or Unreferenced Variables and Arguments"],
    "variable-default-value": ["Default Values for the Variables"],
    "variable-name-type-mismatch": ["Variable/Argument Names", "Variable/Argument Data Types"],
    "verify-execution-missing": ["UI Synchronization"],
    "workflow-obsolete-name-review": ["Unused Flows", "Template Usage"],
    "workflow-placeholder-body": ["Unused Flows", "Project Design"],
    "xaml-file-naming-review": ["Template Usage"],
}


def local_name(tag):
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def line_of(text, needle):
    idx = text.find(needle)
    if idx < 0:
        return None
    return text.count("\n", 0, idx) + 1


def add(checks, check, status, path=None, line=None, detail="", recommendation="", source="detector"):
    checks.append(
        {
            "check": check,
            "template_categories": CHECK_TEMPLATE_CATEGORIES.get(check, []),
            "status": status,
            "path": str(path) if path else "",
            "line": line,
            "detail": detail,
            "recommendation": recommendation,
            "source": source,
        }
    )


def ignored_xaml_url(value, text, start):
    normalized = value.rstrip(".,);]").lower()
    if normalized.startswith(IGNORED_XAML_URL_PREFIXES):
        return True
    context = text[max(0, start - 120) : start + len(value) + 120].lower()
    return "xmlns" in context and "browserurl" not in context


def interesting_xaml_files(root):
    files = []
    for p in root.rglob("*.xaml"):
        rel_parts = {part.lower() for part in p.relative_to(root).parts}
        if rel_parts & {d.lower() for d in GENERATED_DIRS}:
            continue
        files.append(p)
    return sorted(files)


def interesting_cs_files(root):
    files = []
    for p in root.rglob("*.cs"):
        rel_parts = {part.lower() for part in p.relative_to(root).parts}
        if rel_parts & {d.lower() for d in GENERATED_DIRS}:
            continue
        files.append(p)
    return sorted(files)


def parse_xml(path):
    try:
        return ET.parse(path).getroot()
    except Exception:
        return None


def elements(root):
    if root is None:
        return []
    return list(root.iter())


def is_activity_element(elem):
    lname = local_name(elem.tag)
    if lname in METADATA_ELEMENT_NAMES:
        return False
    if lname.startswith(("sap", "sap2010", "x:", "mc:")):
        return False
    return True


def max_activity_depth(elem, depth=0):
    if elem is None:
        return 0
    current = depth + 1 if is_activity_element(elem) else depth
    child_depths = [max_activity_depth(child, current) for child in list(elem)]
    return max([current] + child_depths)


def attr(elem, name):
    for key, value in elem.attrib.items():
        if key == name or local_name(key) == name:
            return value
    return ""


def declared_type_from_snippet(snippet):
    match = TYPE_RE.search(snippet)
    return match.group(1) if match else ""


def declared_default_from_snippet(snippet):
    match = DEFAULT_RE.search(snippet)
    return match.group(1).strip() if match else ""


def usage_count(text, name):
    return len(re.findall(NAME_RE_TEMPLATE.format(name=re.escape(name)), text))


def name_prefix(name):
    cleaned = re.sub(r"^(in|out|io)_", "", name, flags=re.I)
    cleaned = cleaned.lstrip("_")
    first = cleaned.split("_", 1)[0]
    for prefix in sorted(PREFIX_TYPE_HINTS, key=len, reverse=True):
        if first.lower() == prefix:
            return prefix
        if (
            len(first) > len(prefix)
            and first.lower().startswith(prefix)
            and (first[len(prefix)].isupper() or first[len(prefix)] == "_")
        ):
            return prefix
    match = re.match(r"([A-Za-z]+)", first)
    return match.group(1).lower() if match else ""


def prefix_type_mismatch(name, type_name):
    prefix = name_prefix(name)
    expected = PREFIX_TYPE_HINTS.get(prefix)
    if not expected or not type_name:
        return None
    if expected.lower() not in type_name.lower():
        return expected
    return None


def looks_nonempty_default(value):
    if value is None:
        return False
    value = str(value).strip()
    return bool(value and value.lower() not in {"nothing", "null", "none", "\"\""})


def has_meaningful_child(elem):
    ignored = {"WorkflowViewState.IdRef", "ViewStateManager", "TextExpression.NamespacesForImplementation", "TextExpression.ReferencesForImplementation"}
    for child in list(elem):
        if local_name(child.tag) not in ignored:
            return True
    return False


NON_EXECUTABLE_NAMES = METADATA_ELEMENT_NAMES | {
    "Activity",
    "ActivityFunc",
    "ActivityAction",
    "Argument",
    "Boolean",
    "Collection",
    "Dictionary",
    "InArgument",
    "List",
    "Members",
    "Null",
    "OutArgument",
    "Property",
    "Sequence",
    "String",
    "TextExpression.NamespacesForImplementation",
    "TextExpression.ReferencesForImplementation",
    "VirtualizedContainerService.HintSize",
    "VisualBasic.Settings",
    "WorkflowViewStateService.ViewState",
}


def executable_activity_count(elems):
    count = 0
    for elem in elems:
        lname = local_name(elem.tag)
        if lname in NON_EXECUTABLE_NAMES:
            continue
        if lname.endswith((".Arguments", ".Condition", ".CursorPosition", ".Image", ".Target", ".To", ".Value", ".ViewState")):
            continue
        count += 1
    return count


def unescape_xaml(value):
    return html.unescape(str(value or ""))


def normalize_expression(value):
    value = unescape_xaml(value)
    value = value.strip().strip("[]()")
    value = re.sub(r"\s+", "", value)
    return value.lower()


def is_constant_expression(value):
    normalized = normalize_expression(value).strip("\"'")
    return normalized in {"", "nothing", "null", "none", "true", "false"} or re.fullmatch(r"[-+]?\d+(?:\.\d+)?", normalized or "") is not None


def self_comparison_detail(expression):
    expr = unescape_xaml(expression).strip().strip("[]")
    operators = ["<>", "!=", "==", ">=", "<=", "=", ">", "<"]
    for op in operators:
        if op not in expr:
            continue
        lhs, rhs = expr.split(op, 1)
        lhs_norm = normalize_expression(lhs)
        rhs_norm = normalize_expression(rhs)
        if lhs_norm and lhs_norm == rhs_norm and not is_constant_expression(lhs):
            return f"Expression compares the same value on both sides: `{expr}`."
    return ""


def selector_title_is_environment_specific(title):
    title = unescape_xaml(title).strip()
    if "*" in title or "?" in title:
        return False
    if re.search(r"\b(clone|dev|test|uat|qa|stage|stg|sandbox)\b", title, re.I):
        return True
    if re.search(r"\b\d{1,2}[-/][A-Za-z]{3}[-/]\d{2,4}\b|\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b", title):
        return True
    suffix = title.rsplit("-", 1)[-1].strip() if "-" in title else ""
    if suffix and re.fullmatch(r"[A-Z0-9_]{4,}", suffix) and re.search(r"\d", suffix):
        return True
    return False


def workflow_argument_names(path):
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return set()
    return set(ARG_RE.findall(text))


def resolve_workflow_path(root, current_path, workflow_name):
    if not workflow_name:
        return None
    cleaned = unescape_xaml(workflow_name).replace("\\", os.sep).replace("/", os.sep)
    candidates = [
        root / cleaned,
        current_path.parent / cleaned,
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def invoke_argument_keys(snippet):
    return set(re.findall(r'\bx:Key="([^"]+)"', snippet))


def redact_selector_title(title):
    title = unescape_xaml(title)
    if len(title) <= 80:
        return title
    return title[:77] + "..."


def inspect_xaml(root, path, checks):
    rel = path.relative_to(root)
    text = path.read_text(encoding="utf-8", errors="ignore")
    xml = parse_xml(path)
    elems = elements(xml)
    display_names = [attr(e, "DisplayName") for e in elems if attr(e, "DisplayName")]
    display_counter = Counter(display_names)
    executable_count = executable_activity_count(elems)

    idrefs = defaultdict(list)
    for e in elems:
        idref = attr(e, "WorkflowViewState.IdRef")
        if idref:
            idrefs[idref].append(attr(e, "DisplayName") or local_name(e.tag))
    for idref, owners in sorted(idrefs.items()):
        if len(owners) > 1:
            add(
                checks,
                "duplicate-workflowviewstate-idref",
                "candidate",
                rel,
                line_of(text, idref),
                f"WorkflowViewState.IdRef `{idref}` appears {len(owners)} times in this workflow; examples: {', '.join(owners[:3])}.",
                "Repair duplicate IdRef values in Studio or regenerate the affected workflow metadata, then rerun validation.",
                "direct workflow inspection",
            )

    if executable_count == 0:
        add(
            checks,
            "workflow-placeholder-body",
            "candidate",
            rel,
            None,
            "Workflow contains no executable activity beyond metadata/empty containers.",
            "Remove the workflow if obsolete, or implement/document it if it is an intentional extension point.",
            "direct workflow inspection",
        )
    if rel.name.lower() == "process.xaml" and executable_count <= 2 and re.search(r"placeholder|invoke steps of the process", text, re.I):
        add(
            checks,
            "reframework-process-placeholder",
            "review",
            rel,
            None,
            "Process.xaml appears to retain placeholder REFramework process content with little executable business logic.",
            "Confirm whether transaction processing intentionally lives elsewhere; either move business logic into Process.xaml or document the custom REFramework call chain.",
            "direct workflow inspection",
        )

    # Logs
    log_count = sum(1 for e in elems if "LogMessage" in local_name(e.tag) or attr(e, "DisplayName").lower().startswith("log"))
    if log_count == 0:
        add(checks, "missing-workflow-logs", "candidate", rel, None, "No Log Message activity detected.", "Add start/end logs and key branch logs.", "direct workflow inspection")
    else:
        lower_names = " ".join(display_names).lower()
        if "end" not in lower_names and "ended" not in lower_names and "completed" not in lower_names:
            add(checks, "missing-end-log", "candidate", rel, None, "Log activities exist, but no obvious end/completed log was detected.", "Add an end log at the successful workflow exit path.", "direct workflow inspection")

    # Throws without nearby logging.
    for m in re.finditer(r"<[^>]*(?:Throw|Rethrow)[^>]*>", text, re.I):
        start_line = text.count("\n", 0, m.start()) + 1
        previous = text[max(0, m.start() - 2500) : m.start()]
        if "LogMessage" not in previous and "Log Message" not in previous:
            add(checks, "log-before-throw", "candidate", rel, start_line, "Throw/Rethrow has no nearby preceding Log Message in static scan.", "Add a log before Throw/Rethrow with business context.", "direct workflow inspection")

    # Annotations.
    annotations = re.findall(r"Annotation\.AnnotationText=\"([^\"]*)\"", text)
    if rel.name.lower() in {"main.xaml", "process.xaml"} and not annotations:
        add(checks, "missing-main-process-annotation", "candidate", rel, None, "Main/Process workflow has no annotation text detected.", "Add/update a top-level annotation describing this process-specific workflow.", "direct workflow inspection")
    for ann in annotations:
        ann_l = ann.lower()
        if "framework" in ann_l and rel.name.lower() in {"main.xaml", "process.xaml"}:
            add(checks, "stale-reframework-annotation", "candidate", rel, line_of(text, ann), "Annotation appears to retain generic REFramework wording.", "Replace default/copied annotation with process-specific intent.", "direct workflow inspection")

    # Commented-out logic.
    if "CommentOut" in text or "Comment Out" in text:
        add(checks, "commented-out-logic", "candidate", rel, line_of(text, "Comment"), "Commented-out logic detected.", "Remove obsolete commented logic or document why it remains.", "direct workflow inspection")

    # Empty containers.
    container_names = {"Sequence", "While", "If", "TryCatch", "Flowchart", "NCheckState", "CheckState"}
    for e in elems:
        lname = local_name(e.tag)
        if lname in container_names and not has_meaningful_child(e):
            name = attr(e, "DisplayName") or lname
            add(checks, "empty-container", "candidate", rel, line_of(text, name), f"Empty or metadata-only {lname}: {name}", "Remove empty container or annotate why it is intentionally blank.", "direct workflow inspection")

    # Arguments and defaults.
    for m in ARG_RE.finditer(text):
        name = m.group(1)
        snippet = text[m.start() : text.find(">", m.start()) + 1]
        type_name = declared_type_from_snippet(snippet)
        default_value = declared_default_from_snippet(snippet)
        if name.startswith(("in_", "io_")) and "IsRequired" not in snippet and "RequiredArgument" not in snippet:
            add(checks, "argument-isrequired", "candidate", rel, text.count("\n", 0, m.start()) + 1, f"Argument {name} has no required flag in static scan.", "Mark mandatory arguments as required or document optional behavior.", "direct workflow inspection")
        if name.startswith(("in_", "out_", "io_")) and usage_count(text, name) <= 1:
            add(checks, "unused-argument", "candidate", rel, text.count("\n", 0, m.start()) + 1, f"Argument {name} appears only in its declaration in static scan.", "Remove unused arguments or connect them to the intended caller/workflow logic.", "direct workflow inspection")
        expected = prefix_type_mismatch(name, type_name)
        if expected:
            add(checks, "argument-name-type-mismatch", "candidate", rel, text.count("\n", 0, m.start()) + 1, f"Argument {name} has type `{type_name}` but prefix suggests `{expected}`.", "Align argument name prefixes with actual types or remove misleading Hungarian-style prefixes.", "direct workflow inspection")
        if looks_nonempty_default(default_value):
            add(checks, "argument-default-value", "candidate", rel, text.count("\n", 0, m.start()) + 1, f"Argument {name} has a default value in source metadata.", "Remove unsafe test/default values or document intentional optional behavior.", "direct workflow inspection")
        if re.search(r"(ddd|test|sample|dummy)", snippet, re.I):
            add(checks, "argument-default-test-value", "candidate", rel, text.count("\n", 0, m.start()) + 1, f"Argument {name} appears to include a test/default value.", "Remove developer/test defaults from reusable workflows.", "direct workflow inspection")

    for e in elems:
        if local_name(e.tag) != "Variable":
            continue
        name = attr(e, "Name")
        if not name:
            continue
        type_name = attr(e, "TypeArguments")
        default_value = attr(e, "Default")
        name_line = line_of(text, f'Name="{name}"')
        if usage_count(text, name) <= 1:
            add(checks, "unused-variable", "candidate", rel, name_line, f"Variable {name} appears only in its declaration in static scan.", "Remove unused variables or connect them to the intended workflow logic.", "direct workflow inspection")
        expected = prefix_type_mismatch(name, type_name)
        if expected:
            add(checks, "variable-name-type-mismatch", "candidate", rel, name_line, f"Variable {name} has type `{type_name}` but prefix suggests `{expected}`.", "Align variable name prefixes with actual types or remove misleading Hungarian-style prefixes.", "direct workflow inspection")
        if looks_nonempty_default(default_value):
            add(checks, "variable-default-value", "candidate", rel, name_line, f"Variable {name} has a default value in source metadata.", "Remove unsafe default/test values or document why the default is required.", "direct workflow inspection")

    for m in re.finditer(r"<OutArgument[^>]*>\s*\[?(in_[A-Za-z0-9_]+)\]?\s*</", text, re.I):
        name = m.group(1)
        add(checks, "input-argument-assigned", "candidate", rel, text.count("\n", 0, m.start()) + 1, f"Input argument {name} appears on the left side of an assignment.", "Use a local variable for values modified inside the workflow or change the contract to In/Out when appropriate.", "direct workflow inspection")

    for m in re.finditer(r'\b(?:Condition|Expression)="([^"]+)"', text, re.I):
        detail = self_comparison_detail(m.group(1))
        if detail:
            add(
                checks,
                "self-comparison-condition",
                "candidate",
                rel,
                text.count("\n", 0, m.start()) + 1,
                detail,
                "Compare the actual read/current value against the intended expected value and add a failing branch for mismatches.",
                "direct workflow inspection",
            )

    # Hardcoded values.
    for rx, check, rec in [
        (URL_RE, "hardcoded-url", "Move URLs to Config.xlsx or Orchestrator assets and recapture environment-neutral selectors."),
        (LOCAL_PATH_RE, "hardcoded-local-path", "Move local paths to config/assets or runtime temp locations."),
    ]:
        for m in rx.finditer(text):
            value = m.group(0)
            if check == "hardcoded-url" and ignored_xaml_url(value, text, m.start()):
                continue
            add(checks, check, "candidate", rel, text.count("\n", 0, m.start()) + 1, f"Hardcoded value detected: {redact(value)}", rec, "direct workflow inspection")

    if re.search(r"\b(Hello World|TODO|DEBUG|Console\.WriteLine)\b", text, re.I):
        add(checks, "test-debug-artifact", "candidate", rel, None, "Test/debug marker detected.", "Remove test/debug artifacts before production.", "direct workflow inspection")

    if re.search(r"\b(SMTP|Smtp|SendSmtpMail|SmtpMailMessage)\b", text, re.I):
        add(checks, "smtp-auth-roadmap", "review", rel, None, "SMTP/mail automation pattern detected.", "Confirm whether SMTP/basic authentication is used and document the migration path to modern authentication if applicable.", "direct workflow inspection")

    for m in re.finditer(r"<[^>]*(GetRobotAsset|GetRobotCredential)[^>]*\bAssetName=\"([^\"]+)\"", text, re.I):
        activity, asset_name = m.group(1), unescape_xaml(m.group(2)).strip()
        if not asset_name or asset_name.startswith("[") or asset_name.startswith("{x:Null}"):
            continue
        check = "hardcoded-credential-asset-name" if "Credential" in activity else "hardcoded-asset-name"
        add(
            checks,
            check,
            "review",
            rel,
            text.count("\n", 0, m.start()) + 1,
            f"{activity} uses literal Orchestrator asset name `{asset_name}`.",
            "Move asset names to Config.xlsx or a governed configuration source when they vary by environment/folder, or document why the literal asset contract is intentional.",
            "direct workflow inspection",
        )

    decoded_text = unescape_xaml(text)
    seen_selector_titles = set()
    for m in re.finditer(r"title=['\"]([^'\"]+)['\"]", decoded_text, re.I):
        title = m.group(1)
        decoded_line = decoded_text.count("\n", 0, m.start()) + 1
        if selector_title_is_environment_specific(title) and (decoded_line, title) not in seen_selector_titles:
            seen_selector_titles.add((decoded_line, title))
            add(
                checks,
                "environment-specific-selector-title",
                "review",
                rel,
                decoded_line,
                f"Selector title appears environment/date/session-specific: `{redact_selector_title(title)}`.",
                "Use stable attributes, wildcards for known-dynamic title segments, or variables/configuration for environment-specific selector values.",
                "selector scan",
            )

    image_markers = {}
    for m in re.finditer(r"<(?!/)[^>]*(?:ClickImage|FindImage|ImageTarget)(?!\.)\b", text, re.I):
        line = text.count("\n", 0, m.start()) + 1
        image_markers.setdefault(line, m.group(0))
    for m in re.finditer(r'\b(?:TargetType|SearchSteps)="[^"]*Image[^"]*"', text, re.I):
        line = text.count("\n", 0, m.start()) + 1
        image_markers.setdefault(line, m.group(0))
    for line, marker in sorted(image_markers.items()):
        add(
            checks,
            "image-automation",
            "candidate",
            rel,
            line,
            f"Image-based UI automation marker detected: `{marker[:80]}`.",
            "Prefer selectors, anchors, application-specific activities, or explicit state verification; document any unavoidable image dependency and runtime display assumptions.",
            "selector scan",
        )

    for m in re.finditer(r"<[^>]*RetryScope\b[^>]*>.*?</[^>]*RetryScope>", text, re.I | re.S):
        snippet = m.group(0)
        missing = []
        if "NumberOfRetries" not in snippet:
            missing.append("NumberOfRetries")
        if "RetryInterval" not in snippet:
            missing.append("RetryInterval")
        condition_match = re.search(r"<[^>]*RetryScope\.Condition[^>]*>(.*?)</[^>]*RetryScope\.Condition>", snippet, re.I | re.S)
        condition_body = condition_match.group(1) if condition_match else ""
        condition_is_empty = (
            not condition_match
            or re.search(r"<ActivityFunc[^>]*/>", condition_body, re.I)
            or ("DisplayName" not in condition_body and re.search(r"<ActivityFunc\b", condition_body, re.I))
        )
        if condition_is_empty:
            missing.append("state-based success condition")
        if missing:
            add(
                checks,
                "retry-scope-incomplete",
                "candidate",
                rel,
                text.count("\n", 0, m.start()) + 1,
                f"Retry Scope appears to lack explicit {', '.join(dict.fromkeys(missing))}.",
                "Configure bounded retry settings and a condition that proves the expected application or data state was reached.",
                "direct workflow inspection",
            )

    upload_pos = [m.start() for m in re.finditer(r"<[^>]*UploadFile\b", text, re.I)]
    read_pos = [m.start() for m in re.finditer(r"<[^>]*ReadRange\b", text, re.I)]
    delete_pos = [m.start() for m in re.finditer(r"<[^>]*DeleteFile\b", text, re.I)]
    if upload_pos and read_pos and delete_pos:
        add(
            checks,
            "external-file-roundtrip",
            "review",
            rel,
            text.count("\n", 0, min(upload_pos + read_pos + delete_pos)) + 1,
            "Workflow uploads a file to an external document service, reads data from it, and deletes it in the same flow.",
            "Confirm whether external conversion/storage is required; prefer local reads for local files, or document the external dependency and cleanup/retry behavior.",
            "direct workflow inspection",
        )

    for m in re.finditer(r"<[^>]*InvokeWorkflowFile\b[^>]*WorkflowFileName=\"([^\"]+)\"[^>]*>.*?</[^>]*InvokeWorkflowFile>", text, re.I | re.S):
        target_name = m.group(1)
        target_path = resolve_workflow_path(root, path, target_name)
        if not target_path:
            continue
        declared = {arg for arg in workflow_argument_names(target_path) if arg.startswith(("in_", "io_"))}
        if not declared:
            continue
        passed = invoke_argument_keys(m.group(0))
        missing = sorted(declared - passed)
        if missing:
            add(
                checks,
                "invoke-argument-mismatch",
                "review",
                rel,
                text.count("\n", 0, m.start()) + 1,
                f"InvokeWorkflowFile `{target_name}` does not pass declared input/in-out argument(s): {', '.join(missing[:6])}.",
                "Re-import workflow arguments in Studio and pass required arguments, or document why omitted arguments are optional/defaulted.",
                "direct workflow inspection",
            )

    # UI and reliability properties.
    for term, check, rec in [
        ("ContinueOnError=\"True\"", "continue-on-error", "Remove ContinueOnError from critical operations or add explicit post-activity handling."),
        ("Delay ", "fixed-delay", "Replace fixed delays with Check App State, Retry Scope, or wait-for-ready activities."),
        ("tableRow=", "table-row-selector", "Replace table-row selectors with stable attributes, anchors, or extracted-data validation."),
        ("BrowserURL", "browser-url-selector-metadata", "Avoid session/environment-specific BrowserURL metadata in selectors."),
        ("title='*'", "broad-window-selector", "Narrow window selectors and validate the active dialog/window."),
    ]:
        idx = text.find(term)
        if idx >= 0:
            add(checks, check, "candidate", rel, text.count("\n", 0, idx) + 1, f"Pattern `{term}` detected.", rec, "direct workflow inspection")

    if "VerifyExecution" not in text and any(s in text for s in ["NClick", "Click", "NTypeInto", "TypeInto"]):
        add(checks, "verify-execution-missing", "candidate", rel, None, "UI actions detected but no VerifyExecution marker found in static scan.", "Enable Verify Execution or document why it is not applicable for critical UI actions.", "direct workflow inspection")

    lower_text = text.lower()
    has_loop = any(s in lower_text for s in ["foreach", "for each", "while"])
    has_retry_terms = any(s in lower_text for s in ["retry", "attempt", "maxretry", "trycount", "counter"])
    has_retry_scope = "retryscope" in lower_text or "retry scope" in lower_text
    if has_loop and has_retry_terms and not has_retry_scope:
        add(checks, "custom-retry-loop", "review", rel, None, "Loop and retry/attempt indicators detected without an obvious Retry Scope marker.", "Inspect whether the loop is retry behavior; use Retry Scope/Repeat patterns or document why custom retry handling is required.", "direct workflow inspection")

    # Data loop heuristics.
    loop_hits = sum(text.count(x) for x in ["ForEachRow", "For Each Row", "ForEach`1", "For Each"])
    has_filter = any(x in text for x in ["FilterDataTable", "Filter Data Table", ".Where(", "AsEnumerable", "searchPattern"])
    if loop_hits >= 2 and not has_filter:
        add(checks, "data-loop-prefilter", "candidate", rel, None, f"{loop_hits} loop indicators and no obvious FilterDataTable/LINQ/searchPattern.", "Consider filtering before loops or moving heavy processing to SQL/bulk operations.", "direct workflow inspection")

    for name, count in display_counter.items():
        if count > 1 and name.lower() not in {"sequence", "body"}:
            add(checks, "duplicate-display-name", "candidate", rel, line_of(text, name), f"DisplayName `{name}` appears {count} times.", "Use unique activity names that describe the branch/action.", "analyzer-style scan")


def redact(value):
    if value.startswith("http"):
        return "[URL redacted]"
    return value[:120]


def inspect_cs(root, path, checks):
    rel = path.relative_to(root)
    text = path.read_text(encoding="utf-8", errors="ignore")
    patterns = [
        (r"Hello World|Console\.WriteLine|Debug\.WriteLine|TODO|HACK", "cs-debug-artifact", "Remove debug/test statements before production."),
        (r"catch\s*\(\s*Exception\b", "cs-generic-catch", "Use typed exception handling and structured logging/rethrow rules."),
        (r"CopyToDataTable\s*\(", "cs-copytodatatable", "Guard CopyToDataTable with Any()/empty-table handling."),
        (r"DateTime\.Parse\s*\(", "cs-datetime-parse", "Use TryParse/TryParseExact with expected format and explicit failure handling."),
        (r"new\s+(PdfWriter|Document|FileStream|StreamReader|StreamWriter)\b", "cs-disposable-resource", "Use using/finally for disposable resources."),
    ]
    for rx, check, rec in patterns:
        for m in re.finditer(rx, text, re.I):
            add(checks, check, "candidate", rel, text.count("\n", 0, m.start()) + 1, f"C# pattern `{m.group(0)}` detected.", rec, "C# inspection")
    for m in URL_RE.finditer(text):
        add(checks, "cs-hardcoded-url", "candidate", rel, text.count("\n", 0, m.start()) + 1, "Hardcoded URL detected.", "Move URL to configuration or a governed source.", "C# inspection")
    for m in LOCAL_PATH_RE.finditer(text):
        add(checks, "cs-hardcoded-local-path", "candidate", rel, text.count("\n", 0, m.start()) + 1, "Developer/local path detected.", "Move local paths to config or runtime temp locations.", "C# inspection")
    if re.search(r"\b(SMTP|Smtp|SmtpClient|MailMessage)\b", text, re.I):
        add(checks, "cs-smtp-auth-roadmap", "review", rel, None, "C# SMTP/mail pattern detected.", "Confirm whether SMTP/basic authentication is used and document the migration path to modern authentication if applicable.", "C# inspection")


def read_config_workbooks(root, checks):
    if openpyxl is None:
        add(checks, "config-workbook-parse", "blocked", None, None, "openpyxl is not available.", "Install/use openpyxl or manually inspect Config.xlsx.", "config scan")
        return
    for p in sorted(root.rglob("Config.xlsx")):
        rel = p.relative_to(root)
        try:
            wb = openpyxl.load_workbook(p, data_only=True, read_only=True)
        except Exception as exc:
            add(checks, "config-workbook-parse", "blocked", rel, None, f"Could not read workbook: {exc}", "Open workbook manually or repair file.", "config scan")
            continue
        keys = []
        for ws in wb.worksheets:
            for row in ws.iter_rows(min_row=2, values_only=True):
                if not row or row[0] is None:
                    continue
                key = str(row[0]).strip()
                value = "" if len(row) < 2 or row[1] is None else str(row[1]).strip()
                keys.append(key)
                if key == "logF_BusinessProcessName" and value.lower() == "framework":
                    add(checks, "config-business-process-name", "candidate", rel, None, "logF_BusinessProcessName is set to generic `Framework`.", "Set logF_BusinessProcessName to the process/business name.", "config scan")
                if key == "MaxConsecutiveSystemExceptions" and value in {"0", ""}:
                    add(checks, "config-consecutive-system-exceptions", "candidate", rel, None, f"MaxConsecutiveSystemExceptions value is `{value or 'blank'}`.", "Confirm or set an operational circuit-breaker threshold.", "config scan")
                if re.search(r"(test|dev|dummy|sample)", value, re.I):
                    add(checks, "config-test-value", "candidate", rel, None, f"Config key `{key}` appears to contain test/dev wording.", "Confirm environment-specific values are expected for this release.", "config scan")
        for key, count in Counter(keys).items():
            if count > 1:
                add(checks, "config-duplicate-key", "candidate", rel, None, f"Config key `{key}` appears {count} times.", "Remove duplicate config keys or document precedence.", "config scan")


def inspect_project_json(root, path, checks):
    rel = path.relative_to(root)
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        add(checks, "project-json-parse", "blocked", rel, None, f"Could not parse project.json: {exc}", "Repair/inspect project.json manually.", "project manifest")
        return
    project_dir = path.parent
    for ep in data.get("entryPoints", []):
        fp = ep.get("filePath") or ep.get("file")
        if fp and not (project_dir / fp).exists():
            add(checks, "entry-point-path", "candidate", rel, None, f"Entry point `{fp}` does not exist at declared path.", "Correct project.json entry-point paths and validate publish/build.", "project manifest")
    main = data.get("main")
    if main and not (project_dir / main).exists():
        add(checks, "main-path", "candidate", rel, None, f"Main workflow `{main}` does not exist at declared path.", "Correct the main workflow path.", "project manifest")
    text = json.dumps(data)
    if "automationHub" not in text and "AutomationHub" not in text:
        add(checks, "automation-hub-url", "review", rel, None, "No Automation Hub URL/metadata found in project.json.", "If Automation Hub is used by the organization, add the project URL/settings.", "project manifest")
    if data.get("requiresUserInteraction") is True and data.get("isAttended") is False:
        add(checks, "unattended-user-interaction", "candidate", rel, None, "Project is unattended but requires user interaction.", "Document foreground session/runtime prerequisites.", "project manifest")
    project_text = ""
    for source in list(project_dir.rglob("*.xaml")) + list(project_dir.rglob("*.cs")):
        try:
            project_text += "\n" + source.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            pass
    xaml_count = len(
        [
            p
            for p in project_dir.rglob("*.xaml")
            if not ({part.lower() for part in p.relative_to(project_dir).parts} & {d.lower() for d in GENERATED_DIRS})
        ]
    )
    has_component_dirs = any((project_dir / folder).exists() for folder in ["Component", "Components", "SubProcess", "Framework"])
    output_type = str(data.get("outputType") or "").lower()
    if output_type != "library" and xaml_count >= 20 and has_component_dirs:
        add(checks, "library-candidate-review", "review", rel, None, f"Project contains {xaml_count} workflows with component/helper folders.", "Review stable shared components for extraction into governed UiPath libraries where reuse across processes is expected.", "project manifest")
    dependencies = data.get("dependencies") or {}
    if isinstance(dependencies, dict):
        for dep_name in sorted(dependencies):
            if dep_name in DEPENDENCY_USAGE_SKIP:
                continue
            token_parts = [part for part in dep_name.split(".") if part and part.lower() not in {"uipath", "activities"}]
            tokens = token_parts[-2:] if len(token_parts) >= 2 else token_parts
            if tokens and not any(token.lower() in project_text.lower() for token in tokens):
                add(checks, "dependency-usage-review", "review", rel, None, f"Dependency `{dep_name}` has no obvious token match in XAML/C# static scan.", "Confirm dependency usage before retaining or removing it; remove only after proving there are no consuming activities.", "dependency scan")


def inspect_package_hygiene(root, checks):
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        lower_parts = {part.lower() for part in rel.parts}
        if ".screenshots" in lower_parts:
            add(checks, "unused-screenshot", "candidate", rel, None, "Design-time screenshot artifact included.", "Use Studio Remove Unused Screenshots and confirm remaining screenshots are current and non-sensitive.", "package hygiene")
        elif lower_parts & {d.lower() for d in GENERATED_DIRS}:
            add(checks, "generated-artifact", "candidate", rel, None, "Generated/cache artifact included.", "Exclude generated/cache artifacts from source package unless required.", "package hygiene")
        if p.name.startswith("~$") or p.name.startswith("~") and p.suffix.lower() == ".xaml":
            add(checks, "temporary-or-backup-file", "candidate", rel, None, "Temporary/backup file included.", "Remove temp/backup files from deployable source.", "package hygiene")
        if p.name.lower() == "test.xaml":
            add(checks, "test-workflow", "candidate", rel, None, "Test.xaml included in project tree.", "Remove or move test workflow out of production project.", "package hygiene")
        if p.suffix.lower() == ".xaml" and re.search(r"[\s\-]", p.stem):
            add(checks, "xaml-file-naming-review", "review", rel, None, "Workflow file name contains spaces or hyphens.", "Confirm naming convention expectations, such as UpperCamelCase or the customer's documented Studio naming standard.", "package hygiene")
        if p.suffix.lower() == ".xaml" and re.search(r"(%[0-9A-Fa-f]{2}|(?:^|[_\-\s])(old|copy|backup|bak|archive|obsolete)(?:$|[_\-\s\d]))", p.stem, re.I):
            add(checks, "workflow-obsolete-name-review", "review", rel, None, "Workflow file name suggests an encoded, copied, old, backup, or obsolete artifact.", "Confirm whether the workflow is reachable and production-relevant; remove or archive it outside the deployable source if obsolete.", "package hygiene")


def summarize(checks):
    by_check = defaultdict(int)
    by_status = defaultdict(int)
    for item in checks:
        by_check[item["check"]] += 1
        by_status[item["status"]] += 1
    return {"total": len(checks), "by_status": dict(sorted(by_status.items())), "by_check": dict(sorted(by_check.items()))}


def category_summary(checks):
    grouped = defaultdict(list)
    for item in checks:
        grouped[item["check"]].append(item)

    rows = []
    for check, items in sorted(grouped.items()):
        status_counts = Counter(item["status"] for item in items)
        affected = []
        for item in items:
            locator = item["path"] or "project/package"
            if item["line"]:
                locator = f"{locator}:{item['line']}"
            if locator not in affected:
                affected.append(locator)
        rows.append(
            {
                "check": check,
                "template_categories": sorted({cat for item in items for cat in item.get("template_categories", [])}),
                "total_occurrences": len(items),
                "statuses": dict(sorted(status_counts.items())),
                "affected_locations": affected,
                "review_requirement": "Disposition every occurrence before report delivery",
            }
        )
    return rows


def top_scope_counts(items, limit=5):
    counts = Counter()
    for item in items:
        path = item.get("path") or "project/package"
        scope = Path(path).parts[0] if path else "project/package"
        counts[scope] += 1
    parts = [f"{scope}: {count}" for scope, count in counts.most_common(limit)]
    if len(counts) > limit:
        parts.append(f"... plus {len(counts) - limit} more groups")
    return "; ".join(parts)


def representative_examples(items, limit=5):
    examples = []
    for item in items[:limit]:
        locator = item.get("path") or "project/package"
        if item.get("line"):
            locator = f"{locator}:{item['line']}"
        detail = item.get("detail") or ""
        if len(detail) > 120:
            detail = detail[:117] + "..."
        examples.append(f"{locator} - {detail}")
    if len(items) > limit:
        examples.append(f"... plus {len(items) - limit} more occurrences")
    return " | ".join(examples)


def presentation_summary(checks):
    grouped = defaultdict(list)
    for item in checks:
        key = (item["check"], tuple(item.get("template_categories", [])))
        grouped[key].append(item)

    rows = []
    for (check, categories), items in sorted(grouped.items(), key=lambda pair: pair[0][0]):
        recommendation_counts = Counter(item.get("recommendation", "") for item in items if item.get("recommendation"))
        recommendation = recommendation_counts.most_common(1)[0][0] if recommendation_counts else ""
        rows.append(
            {
                "check": check,
                "template_categories": "; ".join(categories),
                "total_occurrences": len(items),
                "affected_scope_summary": top_scope_counts(items),
                "representative_examples": representative_examples(items),
                "recommendation": recommendation,
                "customer_report_guidance": "Use total count, affected scope, and representative examples; keep full occurrence list internal unless appendix requested.",
            }
        )
    return rows


def metric_recommendation(metric, value):
    metric_l = metric.lower()
    if "activity count" in metric_l:
        if value >= 300:
            return "Refactor into smaller workflows or libraries; this size creates high support and change risk."
        if value >= 150:
            return "Review for decomposition into subprocesses and reusable components before production release."
        if value >= 75:
            return "Monitor maintainability and split if this workflow continues to grow."
        return "Maintain current size; no immediate decomposition action based on activity count."
    if "max nesting depth" in metric_l:
        if value >= 12:
            return "Refactor nested branches into smaller workflows or decision helpers."
        if value >= 8:
            return "Simplify branching and review whether guard clauses or subprocesses reduce nesting."
        return "Maintain current branching depth."
    if "variable count" in metric_l:
        if value >= 75:
            return "Reduce variable scope and split workflow responsibilities; high variable count increases support risk."
        if value >= 35:
            return "Review variable scope, remove unused variables, and group related data into clearer structures."
        return "Maintain current variable scope."
    if "argument count" in metric_l:
        if value >= 30:
            return "Redesign workflow interface; high argument count indicates an overly broad contract."
        if value >= 15:
            return "Review which arguments are truly required and consider grouping related inputs."
        return "Maintain current workflow contract size."
    if "invoke workflow count" in metric_l:
        if value >= 30:
            return "Review orchestration boundaries and convert stable shared logic into libraries where appropriate."
        if value >= 15:
            return "Confirm invoked workflow responsibilities are clear and consistently named."
        return "Maintain current componentization pattern."
    if "workflow count" in metric_l:
        if value >= 75:
            return "Review project organization and grouping; consider libraries or clearer folder boundaries."
        if value >= 30:
            return "Maintain a workflow inventory and validate entry points/dead workflows during release review."
        return "Maintain current project structure."
    if "c# file count" in metric_l:
        if value >= 20:
            return "Review coded workflow/helper organization and package stable shared code into libraries where appropriate."
        if value >= 5:
            return "Maintain a C# helper inventory and ensure each file has clear ownership and test coverage."
        return "Maintain current coded helper footprint."
    if "method count" in metric_l:
        if value >= 30:
            return "Split helper code into smaller classes or workflow libraries with targeted tests."
        if value >= 15:
            return "Review helper responsibilities and add focused unit coverage for complex methods."
        return "Maintain current helper-code structure."
    if "statement count" in metric_l:
        if value >= 1000:
            return "Refactor large coded workflow/helper into smaller tested units before production hardening."
        if value >= 500:
            return "Review for decomposition and add tests around high-risk branches."
        return "Maintain current code size; continue monitoring during changes."
    if "class count" in metric_l:
        if value >= 15:
            return "Review class responsibilities and package reusable code into a governed library if shared."
        return "Maintain current class organization."
    return "Review metric in context and document whether action is required."


def metric_observation(metric, value):
    metric_l = metric.lower()
    if any(token in metric_l for token in ["activity count", "workflow count", "c# file count", "method count", "statement count", "class count"]):
        if value == 0:
            return "No measurable items detected."
        if value < 15:
            return "Low structural size."
        if value < 75:
            return "Moderate structural size."
        return "High structural size."
    if "max nesting depth" in metric_l:
        if value < 8:
            return "Manageable nesting depth."
        if value < 12:
            return "Elevated nesting depth."
        return "High nesting depth."
    if any(token in metric_l for token in ["variable count", "argument count", "invoke workflow count"]):
        if value < 15:
            return "Low interface/scope count."
        if value < 35:
            return "Moderate interface/scope count."
        return "High interface/scope count."
    return "Measured value captured for review."


def add_metric(metrics, scope, path, metric, value):
    metrics.append(
        {
            "scope": scope,
            "path": str(path) if path else "",
            "metric": metric,
            "value": value,
            "observation": metric_observation(metric, value),
            "recommendation": metric_recommendation(metric, value),
        }
    )


def workflow_project_and_name(path):
    parts = Path(path).parts
    if len(parts) <= 1:
        return "", str(path)
    return parts[0], str(Path(*parts[1:]))


def workflow_complexity_score(activities, variables, arguments, invokes, max_depth):
    score = 0
    score += min(activities / 50, 8)
    score += min(variables / 15, 5)
    score += min(arguments / 8, 4)
    score += min(invokes / 5, 5)
    score += min(max_depth / 4, 6)
    return round(score, 2)


def workflow_complexity_observation(workflow, activities, variables, arguments, invokes, max_depth):
    parts = []
    if activities >= 300:
        parts.append("very large workflow")
    elif activities >= 150:
        parts.append("large workflow")
    elif activities >= 75:
        parts.append("moderate workflow size")
    if max_depth >= 12:
        parts.append("deeply nested control flow")
    elif max_depth >= 8:
        parts.append("elevated nesting depth")
    if variables >= 75:
        parts.append("high variable count")
    elif variables >= 35:
        parts.append("elevated variable count")
    if arguments >= 30:
        parts.append("large workflow interface")
    elif arguments >= 15:
        parts.append("elevated argument count")
    if invokes >= 15:
        parts.append("heavy orchestration through invoked workflows")
    elif invokes >= 8:
        parts.append("several invoked workflows")

    if not parts:
        return "No structural hotspot based on current thresholds."
    if Path(workflow).name.lower() == "main.xaml" and invokes >= 5:
        return "Large orchestration workflow with several invoked workflows and transition logic."
    return "Workflow shows " + ", ".join(parts) + "."


def workflow_complexity_recommendation(workflow, activities, variables, arguments, invokes, max_depth):
    actions = []
    workflow_name = Path(workflow).name.lower()
    if workflow_name == "main.xaml" and invokes >= 5:
        actions.append("keep Main orchestration-only and avoid adding business logic")
    if activities >= 150:
        actions.append("split high-volume activity groups into smaller workflows or reusable components")
    elif activities >= 75:
        actions.append("monitor workflow growth and split if new logic is added")
    if max_depth >= 12:
        actions.append("refactor nested branches into smaller workflows or decision helpers")
    elif max_depth >= 8:
        actions.append("simplify branch logic where practical")
    if variables >= 35:
        actions.append("remove unused variables and reduce variable scope")
    if arguments >= 15:
        actions.append("review the workflow contract and group related inputs where appropriate")
    if invokes >= 15:
        actions.append("review orchestration boundaries and library candidates")

    if not actions:
        return "Maintain current structure and monitor during future release changes."
    recommendation = "; ".join(dict.fromkeys(actions))
    return recommendation[0].upper() + recommendation[1:] + "."


def collect_workflow_complexity_hotspots(root, limit=20):
    rows = []
    for path in interesting_xaml_files(root):
        rel = path.relative_to(root)
        text = path.read_text(encoding="utf-8", errors="ignore")
        xml = parse_xml(path)
        elems = elements(xml)
        activities = sum(1 for e in elems if is_activity_element(e))
        variables = sum(1 for e in elems if local_name(e.tag) == "Variable")
        arguments = len(ARG_RE.findall(text))
        invokes = sum(1 for e in elems if "InvokeWorkflowFile" in local_name(e.tag)) + text.count("Invoke Workflow File")
        max_depth = max_activity_depth(xml)
        score = workflow_complexity_score(activities, variables, arguments, invokes, max_depth)
        is_hotspot = any(
            [
                activities >= 75,
                variables >= 35,
                arguments >= 15,
                invokes >= 8,
                max_depth >= 8,
            ]
        )
        if not is_hotspot:
            continue
        project, workflow = workflow_project_and_name(rel)
        rows.append(
            {
                "project": project,
                "workflow": workflow,
                "activities": activities,
                "variables": variables,
                "arguments": arguments,
                "invokes": invokes,
                "max_depth": max_depth,
                "observation": workflow_complexity_observation(workflow, activities, variables, arguments, invokes, max_depth),
                "recommendation": workflow_complexity_recommendation(workflow, activities, variables, arguments, invokes, max_depth),
                "_score": score,
            }
        )

    rows.sort(key=lambda row: (-row["_score"], row["project"], row["workflow"]))
    return [{k: v for k, v in row.items() if k != "_score"} for row in rows[:limit]]


def collect_structural_metrics(root):
    metrics = []
    xaml_files = interesting_xaml_files(root)
    cs_files = interesting_cs_files(root)
    add_metric(metrics, "Project", "", "Workflow count", len(xaml_files))
    add_metric(metrics, "Project", "", "C# file count", len(cs_files))

    for path in xaml_files:
        rel = path.relative_to(root)
        text = path.read_text(encoding="utf-8", errors="ignore")
        xml = parse_xml(path)
        elems = elements(xml)
        add_metric(metrics, "XAML workflow", rel, "Activity count", sum(1 for e in elems if is_activity_element(e)))
        add_metric(metrics, "XAML workflow", rel, "Max nesting depth", max_activity_depth(xml))
        add_metric(metrics, "XAML workflow", rel, "Variable count", sum(1 for e in elems if local_name(e.tag) == "Variable"))
        add_metric(metrics, "XAML workflow", rel, "Argument count", len(ARG_RE.findall(text)))
        invoke_count = sum(1 for e in elems if "InvokeWorkflowFile" in local_name(e.tag)) + text.count("Invoke Workflow File")
        add_metric(metrics, "XAML workflow", rel, "Invoke workflow count", invoke_count)

    for path in cs_files:
        rel = path.relative_to(root)
        text = path.read_text(encoding="utf-8", errors="ignore")
        class_count = len(re.findall(r"\bclass\s+\w+", text))
        method_count = len(re.findall(r"\b(?:public|private|protected|internal|static|async|\s)+[\w<>\[\],\s]+\s+\w+\s*\([^;{}]*\)\s*(?:\{|=>)", text))
        statement_count = sum(1 for line in text.splitlines() if line.strip() and not line.strip().startswith("//"))
        add_metric(metrics, "C# file", rel, "Class count", class_count)
        add_metric(metrics, "C# file", rel, "Method count", method_count)
        add_metric(metrics, "C# file", rel, "Statement count", statement_count)

    return metrics


def write_markdown(out_path, result):
    lines = ["# UiPath Review Evidence Extraction", ""]
    lines.append(f"Root: `{result['root']}`")
    lines.append("")
    lines.append("## Summary")
    for k, v in result["summary"]["by_status"].items():
        lines.append(f"- {k}: {v}")
    lines.append("")
    lines.append("## Workflow Complexity Hotspots")
    lines.append("| Project | Workflow | Activities | Variables | Arguments | Invokes | Max Depth | Observation | Recommendation |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---|---|")
    for item in result["workflow_complexity_hotspots"]:
        lines.append(
            "| {project} | {workflow} | {activities} | {variables} | {arguments} | {invokes} | {max_depth} | {observation} | {recommendation} |".format(
                project=escape_md(item["project"]),
                workflow=escape_md(item["workflow"]),
                activities=item["activities"],
                variables=item["variables"],
                arguments=item["arguments"],
                invokes=item["invokes"],
                max_depth=item["max_depth"],
                observation=escape_md(item["observation"]),
                recommendation=escape_md(item["recommendation"]),
            )
        )
    if not result["workflow_complexity_hotspots"]:
        lines.append("| Project | No workflow complexity hotspots exceeded the current thresholds. |  |  |  |  |  | Maintain current structure. | Monitor during future release changes. |")
    lines.append("")
    lines.append("## Structural Metrics With Recommendations")
    lines.append("| Scope | Path | Metric | Value | Observation | Recommendation |")
    lines.append("|---|---|---|---:|---|---|")
    for item in result["structural_metrics"]:
        lines.append(
            "| {scope} | {path} | {metric} | {value} | {observation} | {recommendation} |".format(
                scope=escape_md(item["scope"]),
                path=escape_md(item["path"]),
                metric=escape_md(item["metric"]),
                value=item["value"],
                observation=escape_md(item["observation"]),
                recommendation=escape_md(item["recommendation"]),
            )
        )
    lines.append("")
    lines.append("## Customer-Facing Presentation Summary")
    lines.append("| Check | Template Categories | Occurrences | Affected Scope | Representative Examples | Recommendation |")
    lines.append("|---|---|---:|---|---|---|")
    for row in result["presentation_summary"]:
        lines.append(
            "| {check} | {categories} | {count} | {scope} | {examples} | {recommendation} |".format(
                check=escape_md(row["check"]),
                categories=escape_md(row["template_categories"]),
                count=row["total_occurrences"],
                scope=escape_md(row["affected_scope_summary"]),
                examples=escape_md(row["representative_examples"]),
                recommendation=escape_md(row["recommendation"]),
            )
        )
    lines.append("")
    lines.append("## Category Completeness Summary")
    lines.append("| Check | Template Categories | Occurrences | Statuses | Affected Locations | Review Requirement |")
    lines.append("|---|---|---:|---|---|---|")
    for row in result["category_summary"]:
        statuses = ", ".join(f"{k}: {v}" for k, v in row["statuses"].items())
        locations = format_locations_preview(row["affected_locations"])
        lines.append(
            "| {check} | {categories} | {count} | {statuses} | {locations} | {requirement} |".format(
                check=escape_md(row["check"]),
                categories=escape_md("; ".join(row["template_categories"])),
                count=row["total_occurrences"],
                statuses=escape_md(statuses),
                locations=escape_md(locations),
                requirement=escape_md(row["review_requirement"]),
            )
        )
    lines.append("")
    lines.append("## Evidence Candidates")
    lines.append("| Check | Template Categories | Status | Path | Line | Detail | Recommendation |")
    lines.append("|---|---|---|---|---:|---|---|")
    for item in result["checks"]:
        lines.append(
            "| {check} | {categories} | {status} | {path} | {line} | {detail} | {recommendation} |".format(
                check=escape_md(item["check"]),
                categories=escape_md("; ".join(item.get("template_categories", []))),
                status=escape_md(item["status"]),
                path=escape_md(item["path"]),
                line=item["line"] or "",
                detail=escape_md(item["detail"]),
                recommendation=escape_md(item["recommendation"]),
            )
        )
    out_path.write_text("\n".join(lines), encoding="utf-8")


def write_metrics_csv(out_path, result):
    fieldnames = ["scope", "path", "metric", "value", "observation", "recommendation"]
    with out_path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for item in result["structural_metrics"]:
            writer.writerow(item)


def write_workflow_hotspots_csv(out_path, result):
    fieldnames = [
        "project",
        "workflow",
        "activities",
        "variables",
        "arguments",
        "invokes",
        "max_depth",
        "observation",
        "recommendation",
    ]
    with out_path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for item in result["workflow_complexity_hotspots"]:
            writer.writerow(item)


def write_disposition_csv(out_path, result):
    fieldnames = [
        "check",
        "template_categories",
        "status",
        "path",
        "line",
        "detail",
        "recommendation",
        "source",
        "disposition",
        "finding_id_or_reason",
    ]
    with out_path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for item in result["checks"]:
            writer.writerow(
                {
                    "check": item["check"],
                    "template_categories": "; ".join(item.get("template_categories", [])),
                    "status": item["status"],
                    "path": item["path"],
                    "line": item["line"] or "",
                    "detail": item["detail"],
                    "recommendation": item["recommendation"],
                    "source": item["source"],
                    "disposition": "",
                    "finding_id_or_reason": "",
                }
            )


def write_presentation_summary_csv(out_path, result):
    fieldnames = [
        "check",
        "template_categories",
        "total_occurrences",
        "affected_scope_summary",
        "representative_examples",
        "recommendation",
        "customer_report_guidance",
    ]
    with out_path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for item in result["presentation_summary"]:
            writer.writerow(item)


def format_locations_preview(locations, limit=12):
    if len(locations) <= limit:
        return "; ".join(locations)
    shown = "; ".join(locations[:limit])
    return f"{shown}; ... plus {len(locations) - limit} more. See Evidence Candidates for the full occurrence list."


def escape_md(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def maybe_extract_zip(path, work):
    if path.is_file() and path.suffix.lower() == ".zip":
        target = work / "extracted"
        target.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path) as zf:
            zf.extractall(target)
        return target
    return path


def main():
    ap = argparse.ArgumentParser(description="Extract UiPath TAM-style static review evidence candidates.")
    ap.add_argument("root", help="UiPath project root, extracted package root, or ZIP file")
    ap.add_argument("--out", default="uipath_review_evidence", help="Output directory")
    args = ap.parse_args()

    input_path = Path(args.root).resolve()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    scan_root = maybe_extract_zip(input_path, out)

    checks = []
    for project_json in sorted(scan_root.rglob("project.json")):
        inspect_project_json(scan_root, project_json, checks)
    for xaml in interesting_xaml_files(scan_root):
        inspect_xaml(scan_root, xaml, checks)
    for cs in interesting_cs_files(scan_root):
        inspect_cs(scan_root, cs, checks)
    read_config_workbooks(scan_root, checks)
    inspect_package_hygiene(scan_root, checks)

    result = {
        "root": str(scan_root),
        "summary": summarize(checks),
        "workflow_complexity_hotspots": collect_workflow_complexity_hotspots(scan_root),
        "structural_metrics": collect_structural_metrics(scan_root),
        "presentation_summary": presentation_summary(checks),
        "category_summary": category_summary(checks),
        "checks": checks,
    }
    json_path = out / "uipath_review_evidence.json"
    md_path = out / "uipath_review_evidence.md"
    hotspot_path = out / "uipath_workflow_complexity_hotspots.csv"
    metrics_path = out / "uipath_structural_metrics.csv"
    presentation_path = out / "uipath_evidence_presentation_summary.csv"
    csv_path = out / "uipath_review_disposition_register.csv"
    json_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    write_markdown(md_path, result)
    write_workflow_hotspots_csv(hotspot_path, result)
    write_metrics_csv(metrics_path, result)
    write_presentation_summary_csv(presentation_path, result)
    write_disposition_csv(csv_path, result)
    print(json_path)
    print(md_path)
    print(hotspot_path)
    print(metrics_path)
    print(presentation_path)
    print(csv_path)


if __name__ == "__main__":
    main()
