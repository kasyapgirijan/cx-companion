# Checkmarx companion
- [Investigate a disputed Checkmarx result](docs/FALSE_POSITIVES.md)

**[Start here — first report and everyday workflows](docs/USAGE.md)**

- [Generate PDF and Excel reports or a detailed ticket summary](skills/closure-report/REPORTING.md)
- [Synthetic Jira dump](examples/jira.csv) and [paired evidence](examples/comparison.json)


## Documentation

- [Install and operate on Windows, macOS or Linux](docs/OPERATIONS.md)
- [Assess SAST and SCA closure evidence](docs/REVIEW.md)
- [Build and maintain Claude Code skills](docs/AUTHORING.md)
- [Test the helpers and evaluate Claude manually](docs/EVALUATION.md)

## Getting started

See [hybrid setup](HYBRID.md) for Atlassian, Checkmarx CLI and file modes.


Start with [offline closure review](OFFLINE.md) for the seven skills and read-only workflow.

Seven Claude Code skills and Python 3.9+ offline report processor. Core triage and Git checks use the standard library. For reporting and the full test suite, run `python -m pip install -r skills/closure-report/requirements.txt`. The Python process runs locally. Claude may receive report data, so use only approved environments.

## Install from this repository

Copy the seven subdirectories of skills into the target project's .claude/skills/ directory. Invoke in Claude Code with:

    /checkmarx-companion Review scan.sarif and dependencies.csv for release readiness and draft Jira items.

## Standalone and CI

Export an existing completed scan using [Checkmarx One results show](https://docs.checkmarx.com/en/34965-68640-results.html) in SARIF format. For SCA, map your export to the example CSV headers below. Use one project and scan per invocation.

    python3 skills/checkmarx-companion/triage.py --sarif scan.sarif --sca dependencies.csv --threshold high > review.json
    python3 -m unittest -v

Either input can be omitted. The CSV is a normalized interchange format, not a native Checkmarx schema. Last two columns optional. Blank directness stays unknown.

    package,version,advisory,severity,isDirect,manifest,fixedVersion,license
    demo,1.0,DEMO-1,High,false,package-lock.json,1.1,MIT

Exit 0 means below threshold, 1 means review, 2 means input error. High includes critical. Unknowns always trigger review. Suppressed records remain in scope. Our conservative SARIF policy uses the higher of explicit severity and numeric security-severity when both are recognized. A generic SARIF level is a fallback when both properties are absent. Warning maps to medium, note to info and error to unknown. Invalid numeric scores produce an input error. Only primary result locations with inline URIs are extracted. Counts describe distinct normalized groups, not unique vulnerabilities. Differences outside extracted fields can collapse. Check occurrences and original export before disposition. Empty results do not prove scan coverage. Keep reports outside git.

Original defensive workflow inspired by [Cloudflare's staged review](https://github.com/cloudflare/security-audit-skill). No active testing.

## Reviewing an existing finding

- Use sast-review to verify the reported correction in committed release code and reconcile it with test evidence.
- Use sca-review to compare the reported package with the resolved and shipped versions. Keep reachability and exception decisions separate.
- Use checkmarx-companion for export comparison and closure-validator for the ticket recommendation. Review the [case migration notes](OFFLINE.md#migrating-existing-case-files) before reusing a case file.

The skills guide a reviewer. The Python helpers do not execute builds, inspect source automatically or verify artifact contents. A local Git ancestry check cannot establish that a fix survived.

### Design references

- [OWASP secure code review](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Code_Review_Cheat_Sheet.html) informed the review of context and regression evidence.
- [Checkmarx SAST triage](https://docs.checkmarx.com/en/34965-338662-triaging-sast-results.html) and [SCA reachability states](https://docs.checkmarx.com/en/34965-793856-version-3-66---september-6%2C-2026.html) informed the distinction between scanner state and remediation evidence.
- [GitHub dependency graph](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/enable-dependency-graph) and the [CycloneDX SBOM guide](https://www.cyclonedx.org/guides/OWASP_CycloneDX-Authoritative-Guide-to-SBOM-en.pdf) informed the inventory and product-specific impact checks.

The evidence requirements and severity policy are local project decisions.
