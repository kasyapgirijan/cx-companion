# Using CX Companion

Start with the sample below. It runs locally without Jira, Checkmarx, Claude or application source access. Then choose the workflow that matches the evidence you have.

| Goal | Start with | What you get |
| --- | --- | --- |
| Challenge a scanner match | /false-positive-review | [Advisory evidence and disposition](FALSE_POSITIVES.md) |
| Review a spreadsheet of Jira tickets | /closure-report | PDF and Excel with missing evidence highlighted |
| Explain a single decision | /closure-summary | Leadership summary, technical explanation and draft comment in chat |
| Compare scanner exports | /checkmarx-companion | Triage and coverage differences |
| Check a reported source fix | /sast-review | Release-specific control and regression evidence |
| Check a dependency update | /sca-review | Resolved and shipped version comparison |
| Decide what still blocks closure | /closure-validator | Per-release recommendation for a human reviewer |

## 1. Run a five-minute demo

Use PowerShell in the CX Companion clone. For a first installation, clone the repository and enter the folder first.

~~~powershell
git clone https://github.com/kasyapgirijan/cx-companion.git
Set-Location cx-companion
~~~

For an existing clone, start here. Run each command only after the previous one succeeds.

~~~powershell
git pull --ff-only origin main
python -m pip install -r skills/closure-report/requirements.txt
python -m unittest -v
$demo = Join-Path $env:TEMP ("cx-demo-" + [guid]::NewGuid())
python skills/closure-report/report.py examples/jira.csv $demo --cases examples/comparison.json
Invoke-Item (Join-Path $demo "review.pdf")
Invoke-Item (Join-Path $demo "review.xlsx")
~~~

The output directory must be new. Regenerate $demo to repeat the run. If Windows uses the Python launcher, substitute py -3 for python throughout.

| Ticket | Expected security review | What to show during the demo |
| --- | --- | --- |
| DEMO-17 | HOLD | Baseline and retest observations exist. The demo omits the release checkout for ancestry checks. |
| DEMO-18 | REVIEW REMAINING | Jira says Fixed. One affected dependency path remains in the supplied evidence. |
| DEMO-19 | HOLD | The Jira row lacks a recorded rationale and a matching evidence record. |

Expect two holds and one residual issue. In Excel, open **Tickets** for the decision, **Comparison** for the paired observations and **Evidence** for references. The **Jira drafts** sheet contains text for review. The exporter never posts it. The PDF is suitable for sharing after a confidentiality review.

## 2. Use Claude Code

Follow the [installation instructions](OPERATIONS.md) to install all seven folders. Updating a clone does not update copied skill folders. If Claude lists them as project skills, refresh that project's .claude/skills copies. Keep custom edits backed up. Run the examples below in the Claude Code prompt, not in PowerShell. The sample paths assume you opened Claude Code in the companion clone with the skills installed.

~~~text
/closure-summary Explain DEMO-18 using examples/jira.csv and examples/comparison.json. Give me the recorded reason, remaining evidence, security recommendation and a Jira draft. Use local files only.
~~~

~~~text
/closure-report Export DEMO-18 from examples/jira.csv using examples/comparison.json to a new private folder ../demo-18-review. Include both Excel and PDF. Do not contact Jira.
~~~

For actual reviews, open the application checkout with the skills available. Replace example keys and paths with approved locations. The review skills interpret instructions. Only the Python scripts accept the documented CLI flags. Local-file mode limits evidence sources. Claude itself may still send context to its configured model. For a disconnected review use the Python commands and inspect the evidence yourself.

## 3. Start with your Jira Excel dump

From the companion clone, set a private evidence folder outside the public repository. The following example expects the default Jira extractor filename. Replace the folder and ticket key with your own.

~~~powershell
$evidence = "C:\Reviews\Release-1"
$dump = Join-Path $evidence "jira_security_bugs.xlsx"
$one = Join-Path $evidence "one-ticket"
$batch = Join-Path $evidence "batch"
python skills/closure-report/report.py $dump $one --ticket DEMO-17
python skills/closure-report/report.py $dump $batch
~~~

The second command processes every issue, including open tickets. If you only want resolved items, export a separate values-only workbook containing those rows. Hiding or filtering rows in Excel does not remove them from the input. Use the first worksheet, unique Issue key values, one row per ticket and no formulas. UTF-8 CSV is also supported.

A dump alone produces a gap report. Comparison and Evidence appear only when matching cases exist. The script reads optional Closure reason or Resolution reason columns. If these are absent it cannot reconstruct the reason from Fixed, descriptions or comments. Ask for the recorded decision through the approved Atlassian connection and verify it before adding it to a private copy. Preserve the original dump.

## 4. Gather evidence for the same release

For a connected review in Claude Code:

~~~text
/closure-validator Read DEMO-17 through Atlassian. Identify the stated closure reason, affected instances, fix versions and linked evidence. Cite the relevant comments. Use the local release checkout and the supplied reports. List missing evidence. Draft a comment only.
~~~

For a file-based review, provide the original Jira issue and sanitized reports. Use the following prompts separately as applicable.

~~~text
/checkmarx-companion Compare baseline.sarif and retest.sarif for DEMO-17. Reconcile project, engine, scope, branch, scan IDs and instance mapping. Flag suppressed or unmatched findings.
/sast-review For DEMO-17 compare the supplied fix with the committed release code and regression results. Cite the controlling symbol and explain whether the correction remains.
/sca-review For DEMO-18 compare the original advisory, resolved dependency paths and shipped inventory. Identify any remaining affected copies and uncertainties.
~~~

For optional Checkmarx CLI collection see [hybrid mode](../HYBRID.md). Use SARIF or the [normalized SCA CSV](../README.md#standalone-and-ci). Raw Checkmarx JSON is not directly imported. Cloudflare review output can be supplied as additional evidence. Its absence of findings cannot establish closure.

## 5. Generate the evidence-backed report

The handoff between analysis and the exporter is a reviewed JSON array. A Jira key, a SARIF file or the output of check.py cannot replace it.

1. Copy [the blank case template](../cases.example.json) to cases.json in the private folder. Use one object per ticket, finding, branch and release. Populate the [checker fields](REVIEW.md#case-data-dictionary) from reviewed records.
2. Add release, before, after, expected, proof_ref and all_instances_verified as described in the [reporting guide](../skills/closure-report/REPORTING.md). The [synthetic comparison](../examples/comparison.json) illustrates the paired observations only. It is intentionally incomplete.
3. Match the project, engine, finding, branch and release across both observations. Keep the baseline and retest scan IDs distinct. Record a sanitized proof reference and the observed outcome. Never manufacture missing proof or copy a positive flag from another ticket.
4. Supply a trusted local checkout at the intended release commit. Group cases by checkout. Review different target commits in separate runs and reconcile every listed fix version before deciding on the ticket.

~~~powershell
$repo = "C:\Source\Application"
$cases = Join-Path $evidence "cases.json"
$out = Join-Path $evidence "review-with-evidence"
python skills/closure-validator/check.py $repo $cases
python skills/closure-report/report.py $dump $out --cases $cases --repo $repo
~~~

For check.py an exit code of 1 means a hold. You can still generate a report showing the gaps. Correct invalid input or Git errors before proceeding. The report rechecks the case records. Add --ticket DEMO-17 to the report command to restrict it to a single issue.

## 6. Make the decision

- **HOLD** — Obtain the specific missing evidence or resolve a mismatch.
- **REVIEW REMAINING** — Inspect the residual instance and recommend follow-up or reopening where justified.
- **EXCEPTION REVIEW** — Verify the disposition, approval, scope and expiry separately.
- **REVIEW READY** — A person still needs to inspect the evidence and approve. The checker does not verify the truth of the supplied references.

For a management update, ask the summary skill to distinguish Jira's recorded decision from the security team's recommendation. Use the Tickets sheet for ticket counts. Counting Evidence rows can count one issue multiple times. Keep all customer exports, case records and reports outside this public repository.
