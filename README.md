# Checkmarx companion
See [hybrid setup](HYBRID.md) for Atlassian, Checkmarx CLI and file modes.

 
Start with [offline closure review](OFFLINE.md) for the four skills and read-only workflow.

A Claude Code skill and Python 3.9+ offline report processor. No scanner, tenant access or third-party Python packages required. The Python process runs locally. Claude may receive report data, so use only approved environments.

## Install from this repository

Copy skills/checkmarx-companion into the target project's .claude/skills/ directory. Invoke in Claude Code with:

    /checkmarx-companion Review scan.sarif and dependencies.csv for release readiness and draft Jira items.

## Standalone and CI

Export an existing completed scan using [Checkmarx One results show](https://docs.checkmarx.com/en/34965-68640-results.html) in SARIF format. For SCA, map your export to the example CSV headers below. Use one project and scan per invocation.

    python3 skills/checkmarx-companion/triage.py --sarif scan.sarif --sca dependencies.csv --threshold high > review.json
    python3 -m unittest -v

Either input can be omitted. The CSV is a normalized interchange format, not a native Checkmarx schema. Last two columns optional. Blank directness stays unknown.

    package,version,advisory,severity,isDirect,manifest,fixedVersion,license
    demo,1.0,DEMO-1,High,false,package-lock.json,1.1,MIT

Exit 0 means below threshold, 1 means review, 2 means input error. High includes critical. Unknowns always trigger review. Suppressed records remain in scope. SARIF severity uses result/rule severity properties, level (warning maps to medium, note to info), then numeric security-severity if unknown. Generic error stays unknown without a score. Only primary result locations with inline URIs are extracted. Counts describe distinct normalized groups, not unique vulnerabilities. Differences outside extracted fields can collapse. Check occurrences and original export before disposition. Empty results do not prove scan coverage. Keep reports outside git.

Original defensive workflow inspired by [Cloudflare's staged review](https://github.com/cloudflare/security-audit-skill). No active testing.
