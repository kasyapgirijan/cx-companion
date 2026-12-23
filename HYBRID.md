# Hybrid review

Install the four skill folders per OFFLINE.md. Keep credentials and evidence outside Git. Run commands from this extracted folder. Use a new output directory for every run. Python 3.9+, Git and a private working directory are assumed.

## Existing Atlassian connection

In Claude Code use the installed skill with the approved connector enabled:

    /closure-validator Review DEMO-1 via Atlassian, using ../app and ../evidence. Compare baseline.sarif and retest.sarif against the release. Draft a Jira comment only.

No Jira token or collection step is needed if you already have both reports. For Checkmarx One online access configure the official cx CLI separately on a trusted PATH. To collect two existing reports, replace the UUIDs below with actual scan IDs:

    python3 skills/closure-validator/collect.py DEMO-1 ../evidence ../review-01 --cx auto --baseline 11111111-1111-4111-8111-111111111111 --retest 22222222-2222-4222-8222-222222222222

Point the skill to ../review-01 and the local checkout. The default Jira mode delegates the issue lookup to Claude. Python cannot see its connector. The report marks this as verify_in_claude. If Atlassian is unavailable, supply the Jira export separately. The collector never starts scans.

## Fully local Python

    python3 skills/closure-validator/collect.py DEMO-1 ../evidence ../review-02 --jira file --cx file
    python3 skills/closure-validator/check.py ../app ../evidence/cases.json

Provide jira.json (one issue object with key and fields.status.name), baseline.sarif and retest.sarif under ../evidence. Use cases.example.json as a template after manual review. For normalized SCA CSV use the triage command in README. Claude model calls can transmit data even when using local evidence.

## Optional direct Jira Cloud REST

For standalone use only, set JIRA_SITE (https://your-site.atlassian.net), JIRA_EMAIL and JIRA_TOKEN in the process environment through approved secret management. Use a compatible site API token. Never paste credentials into the prompt. The direct GET retrieves basic metadata only. Supply remediation comments and custom fields separately.

For either service api means online only, file means local only, auto tries online then the matching filename independently. Example with direct REST and local Checkmarx reports:

    python3 skills/closure-validator/collect.py DEMO-1 ../evidence ../review-03 --jira auto --cx file

Review sources.json for failures and fallback. Exit 1 means missing evidence. Exit 0 means collection finished, including pending connector tasks. Neither indicates closure. Verify freshness, both scan identities, exact project, branch and release commit manually. A valid SARIF structure cannot establish these. Treat conflicting live and exported records as a hold. No network access is needed by the Python file modes.

References: [Jira issue API](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issues/) and [Checkmarx results](https://docs.checkmarx.com/en/34965-68640-results.html).
