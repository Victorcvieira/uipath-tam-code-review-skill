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

## Requirements

Required:

- Codex with custom skill support.
- Windows or another environment that can inspect UiPath Studio project files.
- Python 3.10 or newer.
- Python packages from `requirements.txt`:
  - `python-docx` for DOCX structure verification.
  - `openpyxl` for reading `Config.xlsx` workbooks.
- Source access to a UiPath Studio Desktop RPA project folder or ZIP package.

Recommended for full TAM report workflow:

- UiPath CLI (`uip`) installed and authenticated where validation/analyzer commands are needed.
- .NET 8 runtime and SDK for UiPath CLI/RPA validation support.
- LibreOffice and Poppler for DOCX-to-PDF/page-image render QA.
- Existing Codex document tooling, or equivalent local document tooling, for final Word report creation and render inspection.

Useful version checks:

```powershell
python --version
uip --version
dotnet --list-runtimes
dotnet --list-sdks
soffice --version
pdfinfo -v
pdftoppm -v
```

Install Python dependencies:

```powershell
python -m pip install -r requirements.txt
```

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
