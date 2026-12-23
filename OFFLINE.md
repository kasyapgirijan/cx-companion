# Local closure review

Keep Cloudflare's security-audit installation separate. This companion uses the staged review, evidence and verification ideas from https://github.com/cloudflare/security-audit-skill and adds release-specific closure checks. No Cloudflare code or installation required.

Copy all seven directories inside skills into ~/.claude/skills/ on your workstation. Leave the application checkout untouched. Keep evidence in a private directory outside the repository. Use only an approved Claude environment, since model requests may transmit context. For disconnected use run the Python tools alone. Use a trusted local clone with full history and HEAD at the intended release commit. A ZIP permits manual file review only.

Suggested sequence in Claude Code, replacing example paths with approved local paths:

    /sast-review Review DEMO-1 from evidence/jira.json against the supplied release and regression report
    /sca-review Review DEMO-2 using evidence/advisory.json and evidence/tree.json
    /checkmarx-companion Compare evidence/before.sarif and evidence/after.sarif separately
    /closure-validator Review evidence/cases.json against ../app and evidence/ including any Cloudflare review

For offline Python use from the extracted package:

    python3 skills/closure-validator/check.py ../app cases.example.json

The sample intentionally returns HOLD. Copy it outside Git and fill one row per ticket, finding and release. Group by local checkout. Use full commit IDs from the release record, applied fix (backport or squash commit if relevant), and retest. Use local document names plus record IDs for baseline, fix, retest and independent review references. Record the actual scan ID and branch. Allowed result values are absent, present, partial, suppressed, exception, false_positive and unknown.

Set flags only after inspecting the original evidence. Verify the project and ticket mapping, equivalent scan rules and exclusions, scan completion, retained fix at HEAD, passing relevant regression results and independent review. For SCA verify all resolved paths. Never use a blank export as proof of absence.

The script verifies local HEAD and ancestry and checks analyst-supplied fields. It cannot authenticate exports, verify the remote branch tip, detect a revert by ancestry, read Jira automatically or establish the truth of attestations. It returns JSON with exit 0 for rows ready for human review, 1 for holds and 2 for input errors. Reconcile every original instance before recommending closure. A row cannot approve a whole ticket.

Run python3 -m unittest -v in the extracted folder. The closure test creates a temporary Git repository.

## Migrating existing case files

Keep the original V3 fields. Add baseline_scan_id (different from the retest scan_id) and regression_ref to every row. Add control_ref for SAST, for example a release file and symbol with a line range. Add advisory_ref, resolved_tree_ref and artifact_ref for SCA, for example the advisory revision, dependency report row and build inventory digest. The example shows the union of fields. Leave irrelevant fields empty. Missing required evidence produces HOLD. The checker does not authenticate the references or infer them from reports.
