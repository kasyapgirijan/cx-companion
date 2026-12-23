# Operator guide

## Installation on Windows

Use Python 3.9 or newer and Git. Install the reporting dependencies first with `python -m pip install -r skills/closure-report/requirements.txt` in your approved environment. Run the following in PowerShell from the companion repository root. The commands install personal copies, leaving the application repository unchanged. Back up any customized skill folders first. If you already installed project copies, update those instead to avoid reviewing an older copy.

```powershell
git pull --ff-only origin main
python -m unittest -v
$destination = Join-Path $HOME ".claude/skills"
New-Item -ItemType Directory -Force -Path $destination | Out-Null
Get-ChildItem -Directory ./skills | ForEach-Object {
    Copy-Item -Path $_.FullName -Destination $destination -Recurse -Force
}
```

For a project installation use the target project's .claude/skills directory as the destination. On Linux or macOS, from the companion root use `mkdir -p ~/.claude/skills` followed by `cp -R skills/* ~/.claude/skills/`. Open a fresh Claude Code session at the application checkout. Verify that all seven names appear in the skill list. If a skill remains user-only, inspect the active project copy for old frontmatter. Other installed skills can coexist. Cloudflare is optional.

## Choose the evidence path

| Situation | Action |
| --- | --- |
| Local files only | Use the Python file modes in [HYBRID.md](../HYBRID.md). No model is required to run the scripts. |
| Claude has Atlassian | Ask closure-validator to read a named Jira issue. No direct Jira token is required. Confirm the returned issue key and comment coverage. |
| Existing Checkmarx scans | Use the collector with the two actual scan IDs. Review sources.json for fallback before comparing exported reports. |
| Source archive only | Review supplied files manually. Hold ancestry and commit claims until Git evidence is available. |
| Jira Excel or native Checkmarx JSON | Use closure-report for Jira XLSX or CSV. Native Checkmarx JSON still requires mapping to the documented evidence format. Jira issue JSON is a separate input. |

Keep a private evidence directory outside this public repository. Use one directory per project and release. Record the export timestamp, project, commit, branch and filters. Local files may still be sent to the configured model if you invoke Claude. Use only approved services. Never commit the evidence directory.

## A worked example

A synthetic ticket DEMO-17 covers two release branches. The first has a reviewed correction on its target commit. The second has only a developer comment. Keep two evidence records and review each checkout separately. The second release holds the ticket even if the first passes all checks.

With approved local evidence available, invoke skills in Claude Code using natural language after the slash command.

```text
/sast-review Review DEMO-17 against release/1 and the supplied regression record. Cite the committed control.
/sca-review Review DEMO-18 against release/1. Compare the recorded package paths with the supplied artifact inventory.
/checkmarx-companion Compare baseline.sarif with retest.sarif for release/1. Report differences in coverage.
/closure-validator Review DEMO-17 for release/1 and release/2. Use local files only. Draft a Jira comment.
```

The SAST and SCA skills guide a model or reviewer. They do not invoke a scanner. The Python scripts below can be used separately. They assume the current directory is the companion root.

```powershell
python skills/checkmarx-companion/triage.py --sarif ../evidence/baseline.sarif
python skills/checkmarx-companion/triage.py --sarif ../evidence/retest.sarif
python skills/closure-validator/check.py ../app ../evidence/cases.json
```

For each report, compare normalized group counts and occurrence totals to the original export. Triage exit 1 requests review. A threshold result cannot authorize closure. Copy [the blank case template](../cases.example.json) to a private location and fill it from verified evidence. The checker accepts a JSON array for one checkout. Exit 0 means all supplied rows are ready for a human decision, 1 means at least one hold and 2 indicates invalid input or unavailable Git history.

## Handling discrepancies

- If a scan is incomplete, filtered or on a different revision, obtain a comparable retest. Do not assume the finding disappeared.
- If a squash or backport changed a commit ID, identify the actual applied commit and review the code on that release. A shallow checkout may lack the necessary history.
- If two sources conflict, record both references, the affected release and the next evidence needed. Do not select whichever source supports closing the ticket.
- If the collector reports verify_in_claude, the Jira lookup is still outstanding. A successful collection exit code cannot replace it.
- If the local installation differs from the repository, check the active skill scope and recopy changed directories. Reopen Claude Code.

Example Jira draft for the synthetic case

> DEMO-17 remains on hold. The release/1 correction is supported by the reviewed commit and regression report. For release/2, please provide the applied commit and a completed retest for that revision. Security review will resume when both are available.

See [review criteria](REVIEW.md) for the evidence fields and [evaluation](EVALUATION.md) for acceptance scenarios.
