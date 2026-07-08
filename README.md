# UiPath TAM Code Review Agent Skill

Reusable agent skill/playbook for TAM-style offline/static code reviews of UiPath Studio Desktop RPA projects.

This repository is Codex-compatible, but the contents can also be used by other coding-agent applications that can read Markdown instructions, run local scripts, inspect files, and create/edit Word documents.

The portable skill folder lives in:

```text
uipath-tam-code-review/
```

## What It Does

- Extracts deterministic review evidence from UiPath project folders or ZIPs.
- Generates internal evidence artifacts for category completeness and disposition tracking.
- Supports customer-facing DOCX report generation using the bundled Word template.
- Checks common UiPath review patterns across logging, annotations, arguments, selectors, retry/recovery, configuration, package hygiene, workflow complexity, validation output, and report structure.

## Requirement Levels

### Minimum: Static Evidence Extraction

Use this level when you only need the deterministic evidence artifacts.

- Windows, macOS, or Linux environment that can read the UiPath project files.
- Python 3.10 or newer.
- Python packages from `requirements.txt`:
  - `openpyxl` for reading `Config.xlsx`.
  - `python-docx` for DOCX structure verification.
- Source access to a UiPath Studio Desktop RPA project folder or ZIP package.
- Git to clone this repository, or download the repository as a ZIP from GitHub.

Check Python:

```powershell
python --version
python -m pip --version
```

Install Python dependencies:

```powershell
python -m pip install -r requirements.txt
```

Run the extractor:

```powershell
python .\uipath-tam-code-review\scripts\extract_uipath_review_evidence.py "<project-or-zip-path>" --out "<artifact-output-folder>"
```

### Full TAM Report Workflow

Use this level when an agent will generate the customer-facing Word report.

- Everything from the minimum level.
- A coding agent that can:
  - read `uipath-tam-code-review/SKILL.md`;
  - follow the referenced inspection and reporting standards;
  - run local shell/Python commands;
  - create or edit `.docx` files;
  - preserve the bundled Word template structure;
  - keep internal evidence artifacts separate from the customer-facing report.
- DOCX tooling available to the agent. Codex can use its document tooling; other agents need equivalent Word/document editing support.

### UiPath Validation / Workflow Analyzer

Use this level when you want validation/analyzer/build results included in the review.

- UiPath CLI (`uip`) installed.
- UiPath CLI authenticated where required.
- Access to required package feeds, including VPN/proxy/authenticated NuGet feeds when the project depends on private packages.
- .NET 8 runtime and SDK for UiPath CLI/RPA validation support.
- Any project-specific dependencies needed to restore/validate the automation.

Typical checks:

```powershell
uip --version
dotnet --list-runtimes
dotnet --list-sdks
```

### DOCX Render QA

Use this level when you want visual QA of the final Word report.

- LibreOffice for DOCX/PDF conversion.
- Poppler tools for PDF/page-image inspection.

Typical checks:

```powershell
soffice --version
pdfinfo -v
pdftoppm -v
```

## Install For Codex

Copy the skill folder into your Codex skills directory:

```powershell
Copy-Item -Recurse .\uipath-tam-code-review "$env:USERPROFILE\.codex\skills\uipath-tam-code-review"
```

Restart Codex so the skill is rediscovered.

Invoke it with:

```text
$uipath-tam-code-review
```

Then provide a UiPath project folder or source ZIP and ask for a TAM code review report.

## Use With Other Coding Agents

If your coding-agent application supports skill folders, copy or register `uipath-tam-code-review/` using that application's mechanism.

If it does not support skill folders, point the agent at:

```text
uipath-tam-code-review/SKILL.md
```

Then ask it to follow the skill workflow, including:

1. Read `SKILL.md`.
2. Read `references/inspection-gates.md` before source inspection.
3. Read `references/reporting-standard.md` before writing a customer-facing report.
4. Run `scripts/extract_uipath_review_evidence.py` and use the generated evidence/disposition artifacts.
5. Run `scripts/verify_report_structure.py` before final delivery when a DOCX report is generated.

Example agent prompt:

```text
Use the instructions in uipath-tam-code-review/SKILL.md to review this UiPath RPA project.
Generate the internal evidence artifacts, create the customer-facing DOCX report from the bundled template, and run the report structure verification.
```

## Included Files

- `SKILL.md`: main skill instructions.
- `references/inspection-gates.md`: detailed inspection checklist.
- `references/reporting-standard.md`: customer-facing report standard.
- `scripts/extract_uipath_review_evidence.py`: deterministic evidence extractor.
- `scripts/verify_report_structure.py`: DOCX structure and evidence gate.
- `assets/Code Review Report Template V10.docx`: default Word report template.
- `assets/Code Review Report Template V9.docx`: previous report template retained for compatibility.
- `agents/openai.yaml`: optional UI metadata for Codex/OpenAI-style skill surfaces.

No customer-specific calibration artifacts are included.
