---
name: uipath-tam-code-review
description: Perform reusable TAM-style offline/static code reviews for UiPath Studio Desktop RPA projects, especially customer-facing DOCX code review reports from ZIP/project folders. Use when reviewing UiPath .xaml/.cs/project.json/Config.xlsx packages, comparing against a manual review, improving code-review coverage, generating a report from a template, or needing deterministic checks for logs, annotations, arguments, selectors, config, retry/recovery, data manipulation, and package hygiene. Coordinate with installed UiPath skills such as uipath-skill-catalog, uipath-review, uipath-rpa, and uipath-troubleshoot as appropriate.
---

# UiPath TAM Code Review

Use this skill to make UiPath Desktop RPA code reviews repeatable and closer to a TAM/manual Studio inspection. It is generic for UiPath projects and must not encode customer-specific findings from any single engagement.

## Required Routing

1. Load the relevant installed UiPath skill(s) before doing UiPath-specific work.
   - Start with `uipath-skill-catalog` when selecting among UiPath skills.
   - Use `uipath-review` for read-only UiPath review/audit work.
   - Use `uipath-rpa` when the task involves `.xaml` or `.cs` workflows, analyzer/build execution, RPA workflow inspection, or Studio Desktop project details.
   - Use `uipath-troubleshoot` only for root-cause/failure investigations.
   - When `uipath-review` is used for analysis, ignore its chat-only final-report behavior. In this skill, `uipath-review` is an input to the TAM report, not the final deliverable format.
2. Use the documents skill when creating/editing/rendering the final `.docx`.
3. Keep the customer-facing report free of AI/Codex/internal-tool references, finding-source labels, review strategy notes, disposition-register language, and internal QA artifacts.
   - In detailed findings, do not say an evidence item came from Workflow Analyzer, the extractor, a detector, or direct inspection. Present the confirmed issue, affected scope, impact, recommendation, and validation criteria.

## Deliverable Contract

This skill's primary output is a customer-facing Word report.

- A TAM code review run is incomplete until a `.docx` report exists in a `deliverables` or `report` folder.
- Do not end with only a chat summary, Markdown summary, evidence CSV/JSON files, or analyzer/build output.
- If another UiPath skill returns a `Review Complete` chat summary, treat that summary as intermediate review notes and continue to the Word report generation step.
- Do not say `Review Complete` unless the `.docx` exists, structure verification has passed, and render QA has been attempted.
- If report generation is blocked, say the review is blocked or incomplete, name the missing blocker, and provide the evidence artifact paths. Do not present a chat-only summary as the final report.
- The final response must include the generated `.docx` path and a brief verification summary. Internal artifacts may be mentioned only as supporting files.
- Required final deliverable naming pattern: `<ProcessName>_Code_Review_Report.docx` or `<Process Code> - <Process Name> Code Review Report.docx`.
- Required output layout:
  - `<work-dir>\artifacts\...` for internal evidence, validation, and render artifacts.
  - `<work-dir>\deliverables\<report-name>.docx` for the customer-facing Word report.

## Review Workflow

Follow this order. Do not write the final report until the evidence gates are complete.

1. **Machine readiness gate**
   - Before extracting or reviewing project files, inspect the local machine and confirm the review prerequisites are available.
   - Check that the input ZIP/project path is readable, the intended work directory is writable, required bundled skill files exist, Python can run the skill scripts, and document-generation/rendering dependencies are available or can be attempted through the documents skill.
   - Check UiPath CLI/RPA legacy validation availability when validation/analyzer/build execution is planned. Capture the detected command/version or the exact reason it is unavailable.
   - Check network/package-feed readiness when project dependencies may need restore, including whether the environment is likely to require VPN, proxy, authenticated feeds, or local package sources.
   - Classify missing prerequisites as either mandatory blockers or optional/degraded capabilities before continuing.
   - If a mandatory blocker exists, stop the review before evidence extraction or report writing. Tell the user what is blocked, why it matters, and what must be fixed, with artifact paths when available.
   - If an optional dependency or recommended capability is missing, tell the user the impact before proceeding. Continue only after making the reduced coverage or degraded validation/rendering impact explicit.
   - Store the readiness check notes in internal artifacts when artifacts have already been initialized; otherwise include the concise blocker/recommendation summary in the chat response.

2. **Prepare a read-only workspace**
   - Extract the customer ZIP to a working copy.
   - Do not modify customer source files.
   - Identify project roots from `project.json`.
   - Create `<work-dir>\artifacts` and `<work-dir>\deliverables` at the start of the run.
   - Establish the final report path before analysis begins. Use `<work-dir>\deliverables\<report-name>.docx` unless the user explicitly requests a different output folder.

3. **Inventory and analyzer pass**
   - Inventory projects, entry points, XAML/C# counts, dependencies, target framework, Config workbooks, screenshots, Object Repository, generated artifacts, tests, and temporary files.
   - Run UiPath validate/analyze/build when available and safe.
   - For UiPath validation, store the exact command, timeout, stdout/stderr, log file, and `--result-path` JSON as internal artifacts.
   - Use a generous timeout for cold validation runs, typically 180-300 seconds, especially when packages may need restore.
   - If validation times out, treat the result as inconclusive rather than clean or failed. Re-run once with a longer timeout and inspect dependency-restore/feed errors before reporting the validation status.
   - When wrapper stdout conflicts with the `--result-path` validation file, treat the result file as authoritative and preserve both artifacts.
   - If validation output shows missing packages, feed authentication issues, `NU1101`, TLS/proxy failures, or package-cache misses, report these as validation environment/dependency blockers and separate them from workflow implementation defects.
   - Split validation failures by remediation theme. Missing private packages, feed/network access, duplicate XAML metadata, unresolved framework types, and true workflow syntax errors should not be collapsed into one finding.
   - Store raw outputs in internal artifacts only.
   - Translate analyzer/build output into customer-facing impact.
   - Treat every Workflow Analyzer warning row as category evidence, not as summary-only noise. Route each warning to the specific Word template category, calibrate its severity with the severity model, and give it a finding ID or disposition.
   - When analyzer findings have been parsed to a CSV with `project`, `source`, `severity`, `rule`, and `message`, run `scripts/map_workflow_analyzer_results.py <validation_analyzer_findings.csv> --out <validation-artifacts-dir>` and read both generated CSVs before report writing.
   - Use `workflow_analyzer_disposition_register.csv` as a second internal disposition register alongside `uipath_review_disposition_register.csv`; use `workflow_analyzer_group_summary.csv` to draft grouped finding evidence.
   - Populate structural/static metric tables with measured-value recommendations. Do not leave metric recommendations generic.

4. **Deterministic inspection gate**
   - Run `scripts/extract_uipath_review_evidence.py <project-root-or-extracted-root> --out <output-dir>`.
   - Read the generated JSON/Markdown summary, workflow complexity hotspots CSV, presentation summary CSV, structural metrics CSV, and use the disposition register CSV internally to track every occurrence.
   - Use the generated `template_categories` field to route each evidence row to the Word template category. Do not rely on intuition or nearest-looking sections when the field is populated.
   - Treat detector output as evidence candidates requiring reviewer judgment, not as automatically final findings.
   - If a detector fails, fix the detector/environment or manually perform that exact check before report writing.

5. **Direct workflow inspection pass**
   - Use `references/inspection-gates.md`.
   - Inspect actual XAML/C# around candidate evidence.
   - Confirm exact workflow/component/activity/argument/variable names and line numbers where possible.
   - Do not skip Low/Medium cleanup findings because High analyzer findings exist.

6. **Category completeness pass**
   - For each finding category, enumerate all candidate occurrences before deciding how to report it.
   - Before writing `No finding identified` or `N/A`, filter the disposition register by that template category. If any mapped evidence row remains unresolved, inspect and disposition it first.
   - Fill or maintain the disposition register for each evidence row.
   - Fill or maintain the Workflow Analyzer disposition register for each warning/error row. Every analyzer row must end as `included in finding`, `not an issue after inspection`, `duplicate of another occurrence`, or `not applicable with reason`.
   - Place analyzer warning groups in the corresponding finding category. Examples: default/duplicate display names -> Activity Names; variable/argument naming warnings -> Variable/Argument Names; unused variables -> Unused or Unreferenced Variables and Arguments; unused dependencies -> Unused Dependencies; fixed Delay or Verify Execution warnings -> UI Synchronization; selector warnings -> Selectors; DataTable/data-loop warnings -> Data manipulation; deep nesting -> Nested if-else or Project Design.
   - Reconcile Workflow Analyzer and extractor evidence before writing findings. If both evidence sources identify the same issue or occurrence, create one customer-facing finding and mark the overlapping internal row as `Duplicate of another occurrence` or map both rows to the same finding ID.
   - Use the most precise locator/details from either source, but do not create duplicate findings just because the same issue appears in both `workflow_analyzer_disposition_register.csv` and `uipath_review_disposition_register.csv`.
   - For Hard Coded Values, treat `ST-USG-005`/hardcoded activity-argument warnings as overlapping with extractor checks when they point to the same workflow/activity/value. Use the extractor to complement analyzer coverage for selectors, URLs, paths, asset names, Config/C#, and other hardcoded patterns not covered by the analyzer configuration.
   - Do not collapse repeated issues into one generic evidence item.
   - Group findings by distinct root cause and remediation path, not by broad category, severity, or convenience. One finding ID may cover many occurrences of the same issue; it must not cover unrelated checks that require different fixes or validation criteria.
   - Start from the evidence `check` value as the default grouping seed. Split into separate finding IDs when checks have different remediation actions, affected owners, validation criteria, or severity.
   - If the same issue appears in multiple workflows/components, the detailed finding must list each affected workflow/component or reference an occurrence appendix.
   - Use the evidence presentation strategy from `references/reporting-standard.md`: list all occurrences only for small counts; for larger counts, show total count, affected components, grouped summary, and representative examples. Keep the full occurrence list in internal evidence artifacts unless the customer explicitly requests a detailed evidence appendix.
   - Each occurrence must end as `included in finding`, `not an issue after inspection`, `duplicate of another occurrence`, or `not applicable with reason`.
   - Do not mark a template category as `No finding identified` because only one evidence source was clean. Analyzer silence, absence from the extractor, or lack of an obvious regex hit is not proof that the category is clean.
   - A `No finding identified` row requires an internal basis showing the category was reviewed. Do not write that basis as customer-facing source labels such as analyzer result reviewed, detector reviewed, or direct inspection performed.
   - If a manual baseline, prior review, or coverage matrix is provided for the current engagement, treat each baseline item as a run-specific regression test for the agent's review coverage. The agent must reconcile each item through source inspection and either cover it, explain why it is not valid for the current review, or mark it as a confirmed gap before final delivery.
   - Do not promote run-specific baseline findings into reusable rules unless they represent a general UiPath review pattern.

7. **Report writing**
   - Copy the selected Word template to the deliverables folder and populate that copy. Do not treat Markdown or chat output as the report.
   - Use the user-provided template. If none is provided, use `assets/Code Review Report Template V10.docx`.
   - Use `references/reporting-standard.md`.
   - Treat the Word template as a structure contract, not as a styling suggestion.
   - Preserve the template heading order, section names, category tables, roadmap table, and summary section.
   - Do not replace the template with a custom severity-first or finding-first structure.
   - Do not create one `Heading 2` per finding unless that heading already belongs inside a template-approved section.
   - Detailed findings must be entered into the relevant template category tables, even when several categories roll up into the same finding ID.
   - Use the evidence row's `template_categories` values as the primary placement guide. A finding may appear in multiple category tables only when the evidence row is explicitly mapped to those categories or source inspection proves the same issue genuinely belongs in both.
   - Integrate Workflow Analyzer warning groups into detailed finding rows. Do not leave warnings only in the validation/analyzer summary table when they map to a template category.
   - Remove evidence-source wording from customer-facing rows. Write `186 activities use default display names` or `57 variables/arguments do not follow the naming standard`, not `Workflow Analyzer reported 186 warnings`.
   - Use the evidence presentation strategy from `references/reporting-standard.md` for analyzer warning counts: list exact details for small counts, and for larger counts state the total, affected project/workflow/component scope, grouped summary, and representative examples.
- Do not use one umbrella finding ID to populate most categories. If a category contains stale annotations, unused activities, screenshot cleanup, data-loop optimization, Verify Execution gaps, and dependency cleanup, those are separate finding IDs because the remediation and acceptance criteria differ.
- Split validation/build failures by remediation theme when the evidence is specific. For example, duplicate XAML `WorkflowViewState.IdRef` values, unresolved custom activity packages, and missing framework types may all appear under a generic type-resolution error code, but they require separate remediation and acceptance criteria.
- `No finding identified` is allowed only after the category completeness pass has a documented no-issue disposition for that category.
   - Structural Metrics and Static Metrics tables must include recommendations based on the actual numbers/statuses.
   - For `2.5 Static Metrics Summary`, populate a workflow-complexity hotspot table using `uipath_workflow_complexity_hotspots.csv` with columns: Project, Workflow, Activities, Variables, Arguments, Invokes, Max Depth, Observation, Recommendation.
   - Do not populate Static Metrics Summary as raw one-metric-per-row data. Use the hotspot summary for customer readability and keep the full metric rows in internal artifacts or the structural metrics section only when the template requires them.
   - Do not add appendices that describe the review strategy, evidence-extraction process, disposition register, coverage QA, or internal gates.
   - Add a customer-facing evidence appendix only when requested or when the approved template requires it. If included, it must contain only finding IDs, affected components, redacted evidence, recommendations, and validation criteria.
   - Every detailed finding row must include finding ID, workflow/component, affected occurrences/examples, evidence, recommendation, validation/acceptance criteria, risk/impact, and severity.
   - Detailed finding rows must be concise. Do not create row-per-occurrence tables inside the customer report unless the customer requested a detailed evidence appendix.
   - Every roadmap item must reference detailed findings by section and finding ID.
   - Save the completed Word file before starting final QA.

8. **Coverage QA**
   - Before final delivery, compare the report against the inspection gate output:
     - Every check should be `finding created`, `no issue after inspection`, or `not applicable with reason`.
     - Any candidate evidence omitted from the report needs a short internal reason.
     - Every category with multiple occurrences should have a complete occurrence status list.
     - Every template category that has mapped candidate/review rows must have either a customer-facing finding or an internal disposition reason for every mapped row.
     - Every Workflow Analyzer warning/error row should have a mapped category, calibrated severity, disposition, and finding ID/reason in `workflow_analyzer_disposition_register.csv`.
     - Every finding ID should represent one coherent issue/remediation theme. Split any ID that spans unrelated template categories or more than a small set of closely related checks.
   - If validation timed out or was dependency-blocked, confirm the report clearly distinguishes `validation could not fully complete because of environment/dependency issues` from confirmed code defects.
   - Run `scripts/verify_report_structure.py <report.docx> --template <template.docx> --evidence <uipath_review_disposition_register.csv> --analyzer-evidence <workflow_analyzer_disposition_register.csv> --require-dispositions --check-granularity` when analyzer evidence exists, and fix the report if required sections/category tables are missing, if a category is marked clean while mapped evidence is unresolved, if mapped evidence rows lack a disposition/finding reference, or if finding IDs are over-consolidated.
   - Render the DOCX with LibreOffice/Poppler via the documents skill and inspect pages.
   - Confirm the `.docx` exists and has non-zero file size after QA, for example with `Get-Item <report.docx>`.
   - If this file check fails, return to report writing. Do not produce a final response.

9. **Final response**
   - State that the Word report was generated.
   - Provide the `.docx` path.
   - Summarize the structure/evidence/granularity/render verification results.
   - Keep the chat summary short. The DOCX is the deliverable.

## Project-Specific Inputs

Use project-specific materials only as evidence for the current review:

- manual reviews or coverage matrices
- PDD/SDD or process documentation
- customer naming standards
- customer governance/analyzer policies
- release constraints, runtime environment notes, or authentication-roadmap requirements

Do not encode customer names, workflow names, URLs, queues, application names, or one-off manual findings into this skill. Generalize only the review pattern, such as `check for stale annotations`, `reconcile provided baseline items`, or `review SMTP authentication roadmap when SMTP usage is detected`.

## Internal Evidence Sources

Use these source labels only in internal evidence artifacts. Do not show these labels in the customer-facing report:

- `Analyzer`
- `Metric`
- `Direct workflow inspection`
- `Category completeness scan`
- `C# inspection`
- `Config scan`
- `Selector scan`
- `Dependency scan`
- `Project manifest`
- `Documentation comparison`

## Generic Miss-Prevention Checks

The review must explicitly check for:

- Missing start/end logs and missing logs before `Throw`.
- Stale/copied/missing annotations, especially REFramework `Main.xaml` and `Process.xaml`.
- Empty or unused `Sequence`, `While`, `Check App State`, `Try/Catch`, `If`, and validation containers.
- Unused variables/arguments and mandatory arguments not marked `IsRequired`.
- Hardcoded URLs, file paths, queue names, email values, SQL, environment names, and test values.
- `Config.xlsx` quality, including generic values such as `logF_BusinessProcessName = Framework`.
- Project settings such as Automation Hub URL when applicable.
- `ContinueOnError`, fixed `Delay`, missing `Verify Execution`, weak retry patterns, and custom retry loops that should be `Retry Scope` or Repeat/Retry activities.
- Data loops that should pre-filter with Filter Data Table/LINQ/search patterns or move heavy aggregation/sorting to SQL/bulk operations.
- Ineffective validation expressions such as conditions that compare a variable or expression to itself.
- Image-based UI automation, exact environment/date/session-specific selector titles, and selector values that should be wildcarded, parameterized, or verified through stable application state.
- Retry Scope activities that lack explicit retry settings or a state-based success condition.
- Literal Orchestrator asset or credential asset names in workflow activities when the asset contract should be environment configurable.
- Invoke Workflow calls that omit declared input/in-out arguments from the target workflow.
- Local-file upload/read/delete round trips through an external document service when local processing may be sufficient.
- REFramework projects where `Process.xaml` remains a placeholder or transaction processing is routed through an undocumented custom call chain.
- C# debug/test code, generic catches, console output, overwritten input arguments, disposable resource handling, and row-by-row DataTable manipulation.
- Reusable component candidates that should become UiPath libraries.
- SMTP/basic-auth deprecation or email-authentication roadmap where SMTP/basic auth is used.

## Occurrence Completeness Rules

Apply these rules to every finding category:

- Findings must be category-complete, not sample-based.
- A category finding must include the total occurrence count and affected workflow/component summary.
- The report may combine repeated instances into one finding only when every instance is tracked in an internal evidence artifact and the customer-facing row includes a representative summary. Use a customer-facing evidence appendix only if requested.
- Do not combine different check types under one finding ID unless they share the same root cause, recommendation, acceptance criteria, and owner.
- When in doubt, split. A customer can merge remediation tasks later; a report cannot recover missing detail after delivery.
- Avoid phrases such as `multiple workflows`, `some activities`, or `several places` unless immediately followed by the concrete list.
- Do not let severity determine enumeration depth. Low and Medium cleanup categories still require complete occurrence tracking.
- If the detector flags five missing logs, two empty containers, and six hardcoded values, all thirteen candidate occurrences need a disposition before delivery.

## Resources

- `scripts/extract_uipath_review_evidence.py`: deterministic static evidence extractor for UiPath project folders. It emits JSON, Markdown, workflow complexity hotspots CSV, customer-facing presentation summary CSV, structural metrics CSV, and a disposition register CSV.
- `scripts/map_workflow_analyzer_results.py`: deterministic Workflow Analyzer mapping helper. It turns analyzer/build CSV rows into a row-level analyzer disposition register and grouped warning summary with template categories, calibrated severity, suggested finding IDs, recommendations, and validation criteria. Its source-specific columns and filenames are internal; customer-facing report rows must translate the grouped evidence without naming the evidence source.
- `scripts/verify_report_structure.py`: DOCX structure gate that checks generated reports against the template headings, detailed-result category tables, roadmap table, and optional evidence/category conflicts.
- `references/inspection-gates.md`: detailed workflow/C#/config inspection checklist.
- `references/reporting-standard.md`: customer-facing reporting, severity, IDs, roadmap, and render rules.
- `assets/Code Review Report Template V10.docx`: default report template when the user does not provide one.
