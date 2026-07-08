# Reporting Standard

Use this standard for customer-facing UiPath code review reports.

## Deliverable Requirement

The customer-facing deliverable is a Word report.

- Generate a `.docx` report from the approved template for every TAM code review unless the user explicitly requests analysis-only output.
- Do not treat chat text, Markdown, CSV, JSON, or analyzer output as the final customer report.
- Save the report in a `deliverables` or `report` folder and include the path in the final response.
- A final response may summarize key results, but it must not replace the Word report.
- If `.docx` generation fails, clearly state that the review is incomplete and identify the blocker.

## Template Structure Contract

The Word template is mandatory structure, not visual inspiration.

- Preserve the template's section order and section titles.
- Preserve the detailed-result category tables, including categories with no findings.
- Preserve the roadmap and summary sections.
- Do not replace the template with a custom severity-first, finding-first, appendix-first, or narrative report layout.
- Do not create a separate `Heading 2` for each finding when the template expects fixed review categories.
- Put findings inside the matching category table row(s). A single finding ID may appear in several category tables only when the same finding legitimately spans those categories.
- Use the `template_categories` column from the evidence/disposition register as the primary routing source for detailed-result tables.
- When a template category has no finding, mark it as reviewed with `No finding identified` or `Not applicable` only after the category has an internal no-issue disposition.
- Do not use `No finding identified` because the analyzer did not report a rule. Analyzer silence is not a clean bill of health.
- Do not use `No finding identified` when the evidence extractor, direct source inspection, or manual comparison input has unresolved candidate evidence mapped to that category.
- Do not place generic package-hygiene evidence into unrelated category tables such as Comments/Annotations or Data manipulation. Route package artifacts, screenshots, annotations, data loops, selector issues, and synchronization issues to their mapped categories.
- Route analyzer/build messages into the specific template category when the message names one. For example, variable or argument naming messages belong in Variable/Argument Names, unused dependency messages belong in Unused Dependencies, Verify Execution or fixed-wait messages belong in UI Synchronization, and data-loop/DataTable messages belong in Data manipulation.
- Route every Workflow Analyzer warning row to a template category, calibrated severity, and finding ID or disposition. Do not treat warnings as validation-summary-only data.
- Use `workflow_analyzer_disposition_register.csv` and `workflow_analyzer_group_summary.csv` when available. The detailed report row should use the group summary, while the row-level register remains an internal traceability artifact unless the customer requests an evidence appendix.
- Split validation/build messages that share one generic rule/error code into separate findings when remediation differs. For example, duplicate XAML view-state IDs, unresolved custom activity packages, and missing framework type references must not be hidden under one broad validation finding when they require different fixes and acceptance criteria.
- Do not append internal evidence-register summaries, coverage QA tables, disposition registers, or review-strategy notes to the customer-facing report.
- Raw analyzer summaries may appear only in the template's validation/analyzer section, translated into customer language. Category-specific analyzer warnings must still be represented in the corresponding detailed finding category or dispositioned internally.
- If a detailed evidence appendix is explicitly requested, include only customer-facing evidence tied to finding IDs. Do not include internal statuses such as `candidate`, `disposition`, `coverage gate`, or `extractor output`.

## Project-Specific Baselines

Manual reviews, prior reports, coverage matrices, customer standards, PDDs, SDDs, and environment notes are engagement-specific inputs.

- Use them to improve coverage for the current report.
- Reconcile their items against source evidence before final delivery.
- Do not copy their customer names, workflow names, application names, URLs, queue names, or one-off recommendations into reusable skill rules.
- Convert reusable lessons into generic checks, such as `inspect overwritten input arguments`, `review custom retry loops`, or `verify SMTP authentication roadmap when SMTP usage is detected`.

## Customer Language

- Do not paste raw CLI/analyzer/build errors into the report body.
- Convert technical output into: what was found, why it matters, and recommended action.
- Do not describe detailed finding evidence by source, such as `Workflow Analyzer reported`, `the extractor found`, or `direct inspection identified`. State the issue and scope directly.
- Include analyzer rule IDs only when the customer explicitly requires rule traceability or the rule itself is material to the finding; when included, explain it in plain language.
- Redact raw URLs, connection strings, credentials, tokens, session IDs, emails, personal identifiers, and sensitive customer data.

## Finding Row Requirements

Every detailed finding row must include:

- Finding ID
- Workflow / component
- Affected occurrences / examples
- Evidence detail
- Recommendation
- Acceptance / validation criteria
- Risk / impact
- Severity

## Finding Granularity

Finding IDs are remediation units, not category labels.

- Create one finding ID per distinct issue pattern/root cause/remediation path.
- One finding ID may cover many occurrences of the same issue, such as 12 workflows missing end logs.
- Do not use one finding ID for unrelated checks just because they share a category, severity, or general maintainability risk.
- Split findings when evidence rows require different recommendations, validation criteria, owners, or release timing.
- A finding ID should normally appear in no more than two detailed-result categories. If it appears in more, verify it is not an umbrella finding and record the internal justification.
- A finding ID should normally map to one detector `check` value, or a small set of tightly related checks. Examples of tightly related checks are `missing-workflow-logs` with `missing-end-log`, or `hardcoded-url` with `browser-url-selector-metadata` when the same selector URL causes both concerns.
- Do not combine package hygiene, stale annotations, unused activities, data manipulation, UI synchronization, and dependency cleanup into one ID. Those require different remediation steps and acceptance criteria.
- Do not combine distinct Studio-inspection patterns such as image-based automation, exact environment selectors, incomplete Retry Scope configuration, self-comparison validation logic, and invoke argument drift. They may all affect reliability, but customers fix and validate them differently.

Examples:

- Good: `WF-LOG-01` covers missing completion logs across 40 workflows; `WF-LOG-02` covers missing logs before Throw/Rethrow.
- Good: `UI-SYN-01` covers missing Verify Execution; `UI-SYN-02` covers fixed Delay usage; `UI-SYN-03` covers custom retry loops.
- Good: `UI-IMG-01` covers image-based clicks that need selector/state verification; `UI-SEL-01` covers environment-specific window titles; `WF-RET-01` covers Retry Scope definitions without explicit retry settings or success criteria.
- Bad: one `PKG-01` used for annotations, unused activities, backup workflows, generated artifacts, and config accessibility.

## Occurrence-Level Evidence

Do not present category findings as generic observations.

- Do not include internal finding-source labels such as `Direct workflow inspection`, `Category completeness scan`, `Config scan`, or `Analyzer` in customer-facing detailed finding rows.
- Do not write `found by Workflow Analyzer`, `reported by analyzer`, or similar source framing in detailed findings. Use customer-facing issue framing such as `Activities use default display names` or `Variables and arguments do not follow the naming standard`.
- It is acceptable to mention a rule ID only when the customer requested rule-level traceability or the rule itself is material to the finding, but translate the finding into customer language.
- Workflow Analyzer warnings are occurrence-level evidence. Each warning row must map to a finding ID, `no issue after inspection`, `duplicate`, or `not applicable with reason`; repeated warning rows may be grouped only after row-level traceability is preserved internally.
- Workflow Analyzer rows and extractor rows must complement each other, not produce duplicate customer findings. When both sources identify the same occurrence or remediation pattern, keep one finding ID and mark the overlapping internal evidence row as duplicate or mapped to the same finding.
- Use a canonical comparison when reconciling overlap: template category, workflow/component path, activity/config key/value when available, and remediation theme. Prefer the more precise locator/details for the customer-facing row and keep the corroborating source only in internal artifacts.
- For Hard Coded Values, `ST-USG-005`/hardcoded activity-argument evidence should merge with extractor hardcoded-value rows when the workflow/activity/value matches. Separate extractor-only patterns such as selector URLs, local paths, Orchestrator asset names, Config values, and C# literals remain complementary evidence.
- If a category has one occurrence, list that occurrence directly.
- If a category has two to ten occurrences, list every affected workflow/component in the detailed finding row or an immediately adjacent table.
- If a category has more than ten occurrences, include the total count and list the highest-risk examples in the finding row. Keep the full occurrence list in the internal evidence artifacts unless a customer-facing evidence appendix is explicitly requested.
- Redact sensitive values, but keep enough context for the customer to locate and remediate each occurrence.
- Every occurrence from the evidence extractor must map to a finding ID, `no issue after inspection`, `duplicate`, or `not applicable with reason`.
- A template category can be marked clean only after every evidence row mapped to that category has one of those dispositions.

## Evidence Presentation Strategy

Track every occurrence internally, but summarize evidence in the customer-facing report.

- 1 occurrence: list the exact workflow/component/activity/config key.
- 2 to 5 occurrences: list every affected workflow/component in the finding row.
- 6 to 15 occurrences: state the total count, group by project/workflow/component, and list up to 5 representative examples.
- More than 15 occurrences: state the total count, list affected projects/components or the top affected groups, and include up to 5 highest-risk or most representative examples.
- Use grouped summaries such as `46 screenshot artifacts across Performer/.screenshots; representative examples include ...` rather than 46 customer-facing rows.
- Use one row per finding ID by default. Add a compact adjacent evidence table only when it materially improves readability, and keep it grouped rather than row-per-occurrence.
- Keep the exhaustive occurrence list in the internal disposition register. Include a customer-facing evidence appendix only when requested or required by the approved template.
- Representative examples must be selected by remediation value: highest risk, most common pattern, clearest location, or most customer-actionable item.
- Do not hide scope. Even when showing representative examples, state the full occurrence count and affected component scope.

Customer-facing examples:

- `WF-LOG-02 covers 6 workflows missing completion logs: Main.xaml, Process.xaml, Upload.xaml, ...`
- `WF-HCV-01 covers 4 hardcoded URL occurrences; highest-risk examples are Upload.xaml and Login.xaml.`
- `PO-CFG-01 has 1 occurrence: Config.xlsx > Settings > logF_BusinessProcessName.`
- `WF-VAL-01 has 1 occurrence: OrderUpdate.xaml condition compares the same expression on both sides; expected-value validation is ineffective.`
- `WF-INV-01 has 2 invoke argument drift occurrences: CallerA.xaml -> SharedStep.xaml and CallerB.xaml -> SharedStep.xaml.`

Finding ID format:

`<section code>-<category code>-<number> - <short title>`

Section codes:

- `WF`: Workflow Design
- `UI`: UI Automation
- `PO`: Project Organization

Examples:

- `WF-HCV-01 - Hardcoded URL in upload workflow`
- `WF-LOG-02 - Missing log before Throw`
- `WF-ARG-01 - Mandatory argument not marked IsRequired`
- `UI-SEL-02 - Table-row selector dependency`
- `PO-CFG-01 - Generic business process name in config`

## Severity Calibration

- `Critical`: release blocker, material security/compliance risk, likely production data corruption, or deployment failure.
- `High`: likely production failure, data exposure, unreliable transaction status, or major supportability risk.
- `Medium`: reliability, maintainability, portability, or supportability risk for near-term backlog.
- `Low`: cleanup, naming/style, documentation, and maintainability improvements.
- `Info`: positive observations or context.

Do not let analyzer wording alone determine severity. Validate against source evidence and production impact.

Severity hints:

- Treat validation/build blockers that prevent clean package confidence as Critical unless review confirms the issue is isolated to obsolete/unreachable files.
- Treat ineffective value verification, such as a self-comparison in a post-write check, as High when it can allow silent wrong output or false transaction success.
- Treat image automation, environment-specific selector titles, incomplete Retry Scope settings, hardcoded asset names, external file round trips, and REFramework convention drift as Medium by default, then adjust based on runtime criticality and customer constraints.
- Treat Workflow Analyzer warning severity as input, not the final report severity. Default/duplicate names, variable/argument naming, unused variables, unused dependencies, and empty containers are normally Low; fixed Delay, missing Verify Execution, and data-handling warnings are normally Medium; selector warnings are normally High when they can drive wrong UI actions; deep nesting is normally Medium and should be upgraded to High when review confirms core transaction/status/report logic or high complexity.
- Treat obsolete workflow names, missing top-level annotations, and naming cleanup as Low unless they create a confirmed runtime or deployment issue.

## Static Metrics

Populate recommendation columns in structural/static metrics tables.

- Static Metrics Summary must be customer-facing and hotspot-oriented, not a raw metric dump.
- Populate `2.5 Static Metrics Summary` as `Workflow Complexity Hotspots` with these columns: Project, Workflow, Activities, Variables, Arguments, Invokes, Max Depth, Observation, Recommendation.
- Use `uipath_workflow_complexity_hotspots.csv` as the source when available.
- Sort by highest complexity/risk first. Limit the customer-facing table to the most material hotspots, typically the top 10 to 20 rows, and keep full raw metrics in internal artifacts.
- Every metric row must have a recommendation based on the measured number or status.
- Risk metric: provide a concrete action tied to that metric.
- Neutral/positive metric: state the maintenance action, such as `Maintain current pattern`, `No immediate action`, or `Monitor during release validation`.
- Do not write generic recommendations such as `Review as needed`, `Follow best practices`, or `N/A`.
- Do not use a generic `Metric | Value | Observation | Recommendation` table for workflow complexity in the customer report when workflow-level counts are available.

Structural metric examples:

- High XAML activity count: recommend splitting into smaller workflows or reusable components.
- Elevated max nesting depth: recommend simplifying branch logic or extracting decision helpers.
- High variable count: recommend removing unused variables and reducing variable scope.
- High argument count: recommend redesigning the workflow contract or grouping related inputs.
- High invoke workflow count: recommend reviewing orchestration boundaries and library candidates.
- Large C# statement/method count: recommend decomposition and targeted unit coverage.
- Healthy values: recommend maintaining the current pattern and monitoring during future changes.

## Remediation Benefits

Do not reuse a generic remediation-benefit sentence across categories. State the concrete outcome, such as:

- faster incident triage
- cleaner release promotion
- lower support effort
- reduced credential exposure
- better retry/recovery behavior
- stronger auditability
- improved maintainability

## Roadmap Traceability

Every roadmap row must reference detailed findings:

- `3.1 Hard Coded Values - WF-HCV-01`
- `3.2 Selectors - UI-SEL-01, UI-SEL-02`
- `3.3 Handling Sensitive Data - PO-SEC-01`

Prioritize roadmap rows by production risk, not by template order.

## Render QA

Use the documents skill and `render_docx.py`.

Verify:

- `soffice --version`
- `pdfinfo -v`
- `pdftoppm -v`

Prefer LibreOffice/Poppler rendering. Do not use Word COM first. If rendering fails because dependencies are missing, fix environment before final delivery. Inspect generated PNG pages before delivering.
