# Inspection Gates

Use this checklist after inventory/analyzer output and before writing the customer-facing report.

## Structural Metrics Gate

Before report writing:

- Populate structural metrics from the generated `uipath_structural_metrics.csv` when available.
- For each metric row, convert the measured value into a customer-facing recommendation.
- Do not show a metric without a recommendation.
- Recommendations must name the action or maintenance decision implied by the value.
- Healthy metrics should still say what to maintain or monitor.

## XAML Workflow Gates

For each relevant XAML:

- Record workflow path, activity count, variables, arguments, invokes, selectors, delays, and `ContinueOnError`.
- Check start/end logging. If missing, identify the workflow and recommended log location.
- Check every `Throw`/`Rethrow` has a nearby or immediately preceding log with meaningful context.
- Check annotations:
  - missing top annotation
  - default REFramework annotation not updated
  - copied/stale annotation that names the wrong workflow/process
  - commented-out logic that should be removed
- Check empty containers:
  - `Sequence`
  - `While`
  - `If`/`Else`
  - `Try/Catch`
  - `Check App State`
  - validation blocks such as `Check Arguments In/Out`
- Check placeholder workflows:
  - workflows with no executable activity beyond metadata or empty containers
  - REFramework `Process.xaml` files that contain only placeholder comments/logs while transaction logic is invoked elsewhere
  - obsolete/copy/old workflow files that are still included in production source
- Check arguments:
  - mandatory `in_` arguments not marked `IsRequired`
  - default/test values
  - input arguments overwritten inside the workflow
  - unused arguments
  - `InvokeWorkflowFile` calls that omit declared `in_` or `io_` target arguments when the invoked XAML is available
- Check variables:
  - unused variables
  - misleading type prefixes
  - transaction variables left empty after framework changes
- Check hardcoded values:
  - URLs and BrowserURL metadata
  - local paths and user-profile paths
  - queue/folder names
  - email recipients/senders
  - SQL/stored procedure strings
  - environment names and test constants
- Check data manipulation:
  - broad loops over DataTables/lists without pre-filtering
  - opportunities for Filter Data Table, LINQ, `searchPattern`, bulk insert/update, or SQL-side filtering/sorting
  - stored procedure return/output not validated
  - self-comparison conditions such as comparing a read-back value to itself instead of to the expected value
  - local file upload/read/delete round trips through external document services when direct local processing may be sufficient
- Check UI automation:
  - selector stability
  - exact window/title selectors that contain dates, clone/session markers, or environment-specific codes
  - table-row or visible-text dependencies
  - broad window selectors
  - hardcoded delays
  - missing `Verify Execution`
  - custom retry loops instead of Retry Scope/Repeat
  - Retry Scope activities without explicit retry count, interval, or a state-based success condition
  - image/CV dependency and screenshot freshness
  - image-based clicks/targets with `ContinueOnError` or no post-action state verification

## C# Gates

For each `.cs` file:

- Flag `Console.WriteLine`, `Debug.WriteLine`, `Hello World`, `TODO`, temporary `if` blocks, and developer-local paths.
- Check `catch (Exception)` and catch blocks that concatenate or return error text without structured logging/rethrow.
- Check overwritten input-like parameters/arguments.
- Check `CopyToDataTable`, `DateTime.Parse`, row-by-row column assignment, and DataTable loops for empty-set and parsing risk.
- Check `IDisposable` objects use `using`/`finally`.
- Check hardcoded client identifiers, URLs, paths, and sensitive field handling.

## Config And Project Gates

- Parse every `Config.xlsx` / `config.json`.
- Check duplicate keys, missing referenced keys, unused/stale keys, and environment-specific values.
- Check `logF_BusinessProcessName`; it should be process-specific, not generic `Framework`.
- Check retry/circuit-breaker values and whether zero/blank values are intentional.
- Check credential and asset naming.
- Check literal `GetRobotAsset` / `GetRobotCredential` asset names in XAML. Treat them as review candidates unless the asset contract is intentionally fixed and documented; prefer Config.xlsx or a governed configuration source for environment-specific asset names.
- Check `project.json`:
  - target framework and language
  - entry-point path validity
  - Automation Hub URL if the organization uses Automation Hub
  - dependencies and unused dependency warnings
  - attended/unattended and user-interaction flags

## Package Hygiene Gates

- Flag generated/cache folders and files such as `.local`, `.settings`, `.project`, `.tmh`, `.screenshots`, `.codedworkflows`, `bin`, `obj`.
- Flag lock/temp files such as `~$*.xlsx`.
- Flag backup/test workflows such as `Test.xaml` and `~*.xaml`.
- Flag encoded/copy/old/backup workflow names that suggest obsolete source remains in the deployable package.
- Review screenshots for staleness and sensitive content.

## Validation Output Gate

When validation/build output contains many findings under the same rule or error code:

- Group them by remediation theme, not just by rule code.
- Split duplicate XAML `WorkflowViewState.IdRef` values from unresolved package/type references, missing namespaces, invalid enum/member references, and other unrelated type-resolution failures.
- Promote validation-backed blockers to report findings when they prevent clean validation/build/package confidence.
- Preserve raw validation output internally, but translate customer-facing rows into the affected workflow/component, impact, recommendation, and acceptance criteria.

## Workflow Analyzer Warning Gate

Before report writing:

- Parse Workflow Analyzer warning rows into a row-level analyzer disposition register.
- Route every warning row to a specific template category, calibrated severity, and finding ID or disposition.
- Use analyzer message content to seed routing:
  - hardcoded activity arguments, `ST-USG-005`, or hardcoded value warnings -> Hard Coded Values
  - default or duplicate display names -> Activity Names
  - variable or argument naming/prefix warnings -> Variable/Argument Names
  - unused variables or arguments -> Unused or Unreferenced Variables and Arguments
  - unused dependency warnings -> Unused Dependencies
  - empty validation containers -> Unnecessary Sequences or Unused Activities
  - fixed Delay, Verify Execution, or wait-state warnings -> UI Synchronization
  - selector, idx, tableRow, or wildcard warnings -> Selectors
  - DataTable, data-loop, or conversion warnings -> Data manipulation
  - deeply nested activities -> Nested if-else and, when core workflow complexity confirms materiality, Project Design
- Calibrate severity with the report severity model rather than copying analyzer severity. Low-severity analyzer cleanup still requires complete occurrence tracking.
- Summarize confirmed issue evidence using the evidence presentation tiers: 1 exact occurrence, 2-5 all occurrences, 6-15 grouped scope plus up to 5 examples, more than 15 total count plus affected scope and representative examples.
- When drafting customer-facing rows, remove source labels and analyzer phrasing. State the observed issue and affected scope, not that Workflow Analyzer reported it.
- Keep the full analyzer warning row list in internal artifacts unless the customer explicitly requests a detailed evidence appendix.

## Cross-Source Deduplication Gate

Before report writing:

- Reconcile Workflow Analyzer and extractor registers by template category, workflow/component path, activity/config key/value when available, and remediation theme.
- Do not create separate customer-facing findings for the same issue because it appears in both registers.
- For exact overlap, keep one finding ID and mark the lower-resolution or redundant internal row as `Duplicate of another occurrence`, or map both rows to the same finding ID when both provide useful traceability.
- For partial overlap, merge into one finding only when the recommendation, validation criteria, owner, and remediation action are the same; otherwise split by remediation theme.
- Use the more precise locator/details in the customer-facing row and keep corroborating evidence source details internal.
- For Hard Coded Values, merge `ST-USG-005`/hardcoded activity-argument warnings with extractor hardcoded-value rows when they identify the same workflow/activity/value. Keep extractor-only hardcoded patterns such as selector URLs, local paths, asset names, Config values, and C# literals as complementary occurrences.

## Coverage Gate

Before report writing, create an internal status for each gate:

- `Finding created`
- `No issue after inspection`
- `Not applicable`
- `Blocked with reason`

Do not leave a gate uninspected.

## Category Completeness Gate

For every issue category, build a complete occurrence list before drafting the report.

Use the generated `uipath_review_disposition_register.csv` when available.
Use the `template_categories` column as the routing key into the Word template categories.

Minimum columns:

- Check/category
- Template category or categories
- Workflow/component
- Activity/argument/variable/config key/file
- Line number or nearest stable locator
- Evidence detail
- Disposition
- Finding ID or exclusion reason

Required dispositions:

- `Included in finding`
- `No issue after inspection`
- `Duplicate of another occurrence`
- `Not applicable`
- `Blocked with reason`

Rules:

- Do not report only the first or strongest example.
- Before marking a template category as `No finding identified` or `Not applicable`, filter the disposition register for that category and verify every mapped row has a final disposition.
- Do not use generic evidence such as `hardcoded values were found in several workflows` without listing the workflows and values in redacted form.
- If a category has more examples than fit cleanly in the detailed finding row, summarize the risk in the row, state the total occurrence count, group affected components, include representative examples, and keep the full occurrence list in the internal evidence artifact unless a customer-facing evidence appendix is explicitly requested.
- One finding can cover many occurrences, but the occurrence list must still show every affected workflow/component.
- Split finding IDs by remediation theme. Use the evidence `check` value as the default grouping key, then merge only tightly related checks that share the same recommendation and validation criteria.
- Do not assign one finding ID to multiple unrelated categories to make the table easier to populate.
- Low-severity cleanup categories still need complete occurrence dispositions.
- Keep category routing specific: screenshot artifacts belong in Unused Screenshots, stale/copied annotations in Comments/Annotations, loop/filtering issues in Data manipulation, Verify Execution/fixed wait issues in UI Synchronization, and dependency candidates in Unused Dependencies.

Granularity examples:

- Separate missing end logs from missing pre-Throw logs.
- Separate stale annotations from generated/cache package artifacts.
- Separate missing Verify Execution from fixed Delay and custom retry loops.
- Separate broad DataTable/list loops from C# `CopyToDataTable` empty-set risk and row-by-row report-generation code.
- Separate unused variables/arguments from required argument metadata and default/test values.

Customer-facing evidence tiers:

- 1 occurrence: exact location.
- 2 to 5 occurrences: list all locations.
- 6 to 15 occurrences: total count, grouped affected scope, up to 5 representative examples.
- More than 15 occurrences: total count, top affected groups, up to 5 representative/highest-risk examples, full details retained internally.
