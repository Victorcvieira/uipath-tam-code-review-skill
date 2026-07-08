# UiPath TAM Code Review Skill

Reusable skill/playbook for TAM-style offline/static code reviews of UiPath Studio Desktop RPA projects.

The portable skill folder lives in:

```text
uipath-tam-code-review/
```

Coding agents should consume the skill from `uipath-tam-code-review/SKILL.md` and follow the workflow and referenced files defined there.

## What It Does

- Extracts deterministic review evidence from UiPath project folders or ZIPs.
- Generates internal evidence artifacts for category completeness and disposition tracking.
- Supports customer-facing DOCX report generation using the bundled Word template.
- Checks common UiPath review patterns across logging, annotations, arguments, selectors, retry/recovery, configuration, package hygiene, workflow complexity, validation output, and report structure.

## Get From GitHub

Clone the repository:

```powershell
git clone https://github.com/Victorcvieira/uipath-tam-code-review-skill.git
cd .\uipath-tam-code-review-skill
```

Or download the repository ZIP from GitHub and extract it locally.

The folder to register or provide to your coding-agent application is:

```text
uipath-tam-code-review/
```

If your agent expects skills in a local skills directory, copy that folder there. Example for a Codex-style local skills directory:

```powershell
Copy-Item -Recurse .\uipath-tam-code-review "$env:USERPROFILE\.codex\skills\uipath-tam-code-review"
```

If your agent does not have a skill registry, point it at:

```text
uipath-tam-code-review/SKILL.md
```

## Requirements

Minimum requirements for static evidence extraction:

- Windows, macOS, or Linux environment that can read the UiPath project files.
- Python 3.10 or newer.
- Python packages from `requirements.txt`:
  - `openpyxl` for reading `Config.xlsx`.
  - `python-docx` for DOCX structure verification.
- Source access to a UiPath Studio Desktop RPA project folder or ZIP package.
- Git to clone this repository, or the ability to download/extract the GitHub ZIP.

Install Python dependencies:

```powershell
python --version
python -m pip --version
python -m pip install -r requirements.txt
```

Additional requirements for a complete TAM report workflow:

- A coding-agent application that can read Markdown instructions, run local shell/Python commands, inspect source files, and create/edit `.docx` files.
- DOCX tooling available to the agent for populating the bundled Word template.
- UiPath CLI (`uip`) installed and authenticated when validation/analyzer/build results are required.
- Access to required UiPath/NuGet package feeds, including VPN/proxy/authenticated feeds when the project depends on private packages.
- .NET 8 runtime and SDK for UiPath CLI/RPA validation support.
- LibreOffice and Poppler when visual render QA of the DOCX report is required.

Useful checks:

```powershell
uip --version
dotnet --list-runtimes
dotnet --list-sdks
soffice --version
pdfinfo -v
pdftoppm -v
```

## Run The Evidence Extractor Directly

The extractor can be run without an agent when you only want the internal evidence artifacts:

```powershell
python .\uipath-tam-code-review\scripts\extract_uipath_review_evidence.py "<project-or-zip-path>" --out "<artifact-output-folder>"
```

The full report workflow is defined in:

```text
uipath-tam-code-review/SKILL.md
```

## Included Files

- `SKILL.md`: main skill instructions.
- `references/inspection-gates.md`: detailed inspection checklist.
- `references/reporting-standard.md`: customer-facing report standard.
- `scripts/extract_uipath_review_evidence.py`: deterministic evidence extractor.
- `scripts/verify_report_structure.py`: DOCX structure and evidence gate.
- `assets/Code Review Report Template V10.docx`: default Word report template.
- `assets/Code Review Report Template V9.docx`: previous report template retained for compatibility.
- `agents/openai.yaml`: optional UI metadata for skill-aware agent surfaces.

No customer-specific calibration artifacts are included.
