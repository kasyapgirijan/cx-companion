# Export a closure review

Install Python 3.9+ and the dependencies in this folder using your approved package source. Install the sibling closure-validator directory too. Run commands below from the companion checkout. During review, use an access-controlled directory outside Git. The script refuses to reuse an existing output folder.

```powershell
python -m pip install -r skills/closure-report/requirements.txt
python skills/closure-report/report.py examples/jira.csv ../sample-report --cases examples/comparison.json
python skills/closure-report/report.py ../jira_security_bugs.xlsx ../single-review --ticket DEMO-17
python skills/closure-report/report.py ../jira_security_bugs.xlsx ../batch-review --cases ../cases.json --repo ../app
```

In Claude Code ask `/closure-report Export DEMO-17 from ../jira_security_bugs.xlsx to ../review-17 with the supplied comparison records`. For a narrative without file generation ask `/closure-summary Explain DEMO-17 and list any missing proof`. The CLI flags above belong to report.py.

## Inputs

Read a UTF-8 CSV or first worksheet of a values-only XLSX. Use one row per Jira key. The required column is Issue key. Other supported columns are Summary, Status, Resolution, Resolution Date, Severity, Fix versions and Security Status - Next Version. The equivalent underscore names work too. Optional Closure reason or Resolution reason supplies the documented rationale. The standard Jira extractor may omit these. A resolution label is insufficient to establish why a decision was made. The script does not extract comments from free text. Never include raw descriptions, credentials or executable payloads in the proof fields.

To enrich a report, start with the case array for the closure checker. Each row covers one original instance and release. Add these fields as shown in the repository's examples/comparison.json. The example is intentionally incomplete to demonstrate holds.

| Field | Meaning |
| --- | --- |
| release | Exact Jira fix version. Separate multiple Jira versions with commas or semicolons and supply a record for each. |
| before, after | Two objects each containing project, engine, finding, branch, release, scan_id and observed. Map changed identifiers to the reviewed original instance first. Keep the raw identifiers in the referenced records. |
| expected | The acceptance criterion for this instance. |
| proof_ref | Reference to an approved redacted test result, screenshot or artifact comparison. The observations supply the proof narrative. The script does not fetch or embed attachments. |
| all_instances_verified | Set true only after comparing the full original instance list with the supplied rows. Required for ticket-level review readiness. |

Use one release checkout per run for Git checks. Different target revisions require separate reviews. Only the exact project, engine, finding, branch, release and associated scan IDs qualify for comparison. A missing or unequal field blocks the comparison. Scope and mapping are analyst attestations. The report cannot recognize a misleading observation or verify document contents. Inspect both records before sign-off.

## Outputs

- review.pdf includes the run totals, Jira disposition, recorded reason, review explanation, paired observations, proof references and draft Jira comments.
- review.xlsx includes Overview, Tickets and Jira drafts. With case rows, Comparison places before and after side by side and Evidence retains detailed references. Use Tickets for counts and Evidence for individual findings.
- HOLD indicates an evidence gap. REVIEW REMAINING indicates a reported residual issue. EXCEPTION REVIEW requires separate disposition. REVIEW READY still requires approval. No status is written back to Jira.

Check the report against the source rows. The script assumes plain text suitable for the built-in PDF font. Verify non-Latin text against the XLSX. Use only sanitized exports, as summaries and evidence are reproduced. A successful run means files were created, not that tickets passed review.
