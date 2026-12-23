# Reviewing a disputed Checkmarx result

Install false-positive-review alongside the other skills. This is a Claude Code review procedure. Online research depends on the web tools and permissions available to your client. There is no background feed or automatic CVE lookup in the Python exporter.

## Example prompts

    /false-positive-review Online. Cross-check CVE-2021-44228 against Apache and the CVE record. Compare the original Checkmarx assertion with my supplied inventory. Cite the affected artifact and ranges. Keep all private details local.

    /false-positive-review Offline. Review the supplied distribution bulletin, installed package revision and original SCA export. Does a backport explain the mismatch?

    /false-positive-review Offline. Assess the reported SAST rule against the original committed control and supplied regression report. Separate the original disposition from any later correction.

If the model itself is remote, using local evidence can still transmit context to the model provider. Use an approved environment. The online instruction restricts public searches to public identifiers.

## Worked decision

For CVE-2021-44228, [Apache's security advisory](https://logging.apache.org/security.html) identifies log4j-core as affected. An API-only application without core is outside that component scope. If the original report maps that CVE to log4j-api alone, inspect the original packaged inventory for any bundled or transitive core before drawing an application-level conclusion. A mistaken association on one artifact and a valid finding on another can coexist.

| Supplied evidence | Recommendation |
| --- | --- |
| Exact original artifact contradicts the affected component | Candidate for false-positive review, with supporting references |
| Original artifact affected, later version patched | Validate remediation separately |
| Distribution bulletin confirms the installed revision contains the backport | Product-specific not-affected review |
| Only a newer clean scan, unsupported reachability or an unverified claim | Hold for original evidence |

## Source checklist

- Use the [CVE record](https://www.cve.org/), the product maintainer and the downstream distribution for identity and scope.
- Compare ecosystem ranges with the [OSV schema](https://ossf.github.io/osv-schema/) or [GitHub Advisory Database](https://github.com/advisories). Review [NVD](https://nvd.nist.gov/) configuration criteria as a cross-check.
- See [Red Hat's backporting explanation](https://access.redhat.com/security/updates/backporting) for why a version prefix alone can mislead.
- Record advisory revisions and dates so the team can revisit a decision after a correction. Never treat a suggested disposition as permission to suppress findings.
