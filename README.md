# UiPath TAM Code Review Codex Skill

Reusable Codex skill for TAM-style offline/static code reviews of UiPath Studio Desktop RPA projects.

The installable skill lives in:

```text
uipath-tam-code-review/
```

## What It Does

- Extracts deterministic review evidence from UiPath project folders or ZIPs.
- Generates internal evidence artifacts for category completeness and disposition tracking.
- Supports customer-facing DOCX report generation using the bundled Word template.
- Checks common UiPath review patterns across logging, annotations, arguments, selectors, retry/recovery, configuration, package hygiene, workflow complexity, and validation output.

## Install

Copy the skill folder into your Codex skills directory:

```powershell
Copy-Item -Recurse .\uipath-tam-code-review "$env:USERPROFILE\.codex\skills\uipath-tam-code-review"
```

Restart Codex so the skill is rediscovered.

## Use

In Codex, invoke:

```text
$uipath-tam-code-review
```

Then provide a UiPath project folder or source ZIP and ask for a TAM code review report.

## Included Files

- `SKILL.md`: main skill instructions.
- `references/inspection-gates.md`: detailed inspection checklist.
- `references/reporting-standard.md`: customer-facing report standard.
- `scripts/extract_uipath_review_evidence.py`: deterministic evidence extractor.
- `scripts/verify_report_structure.py`: DOCX structure and evidence gate.
- `assets/Code Review Report Template V10.docx`: default Word report template.

No customer-specific calibration artifacts are included.

