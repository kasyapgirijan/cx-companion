# How to assess a closure claim

## Decision sequence

1. Freeze the expected set of tickets, findings, applications and releases before looking at resolution labels. Document missing mappings. The checker cannot detect an omitted row.
2. Compare original and retest coverage. Match project, engine, branch, commit, rules, exclusions, completion and instance identity. Keep a suppressed or filtered result separate from a correction.
3. Review the relevant committed correction or deployed package evidence. Record contradictions and missing evidence explicitly.
4. Check regression evidence for the reviewed build. Obtain a separate reviewer record. A repeated model run cannot establish independent approval.
5. Run the checker on each checkout. Reconcile all rows before recommending a ticket action. A human reviewer retains the decision.

## Case data dictionary

| Fields | Expected evidence |
| --- | --- |
| ticket, project, finding, engine | Exact Jira key, project and original instance identifier. Use SAST or SCA. |
| branch, scan_branch | Intended release branch and actual scan branch. Both must agree. The checker compares the supplied strings. Verify release identity separately. |
| release_sha, scan_sha, fix_sha | Full commit IDs. The first two must equal local HEAD. The applied fix must be an ancestor or HEAD itself. |
| baseline_scan_id, scan_id | Distinct original and retest scan identifiers. Verify dates and project binding manually. |
| baseline_ref, fix_ref, retest_ref | Private document references with record IDs or relevant sections. |
| review_ref, regression_ref | Independent review and relevant test execution for this release. |
| control_ref | SAST only. Committed file, symbol and location of the correction. |
| advisory_ref, resolved_tree_ref, artifact_ref | SCA only. Applicable advisory revision, resolved dependency evidence and release inventory. |
| mapping_verified, scope_equivalent, scan_complete | Boolean attestations about identity, coverage and completion. |
| fix_still_present, regression_passed, independent_review | Boolean attestations about release contents, tests and separate review. |
| resolved_tree_clear | SCA only. True only after all relevant resolved instances are reconciled. |
| result | absent, present, partial, suppressed, exception, false_positive or unknown. Only absent can progress to human review. |

The script validates reference presence, not truth. Use JSON booleans. References must lead to inspectable records. Never insert placeholder text to clear a hold. A case that passes with fabricated references is an invalid review.

## SAST example

A ticket originally identified a missing server-side access decision. A UI-only change does not evidence that decision. Review the reported server operation at the release SHA and existing allowed and denied regression cases. If a later revert removed the correction, record the contradiction even when the original commit remains in history. These checks depend on the reviewer.

## SCA example

A lockfile records the corrected direct package and a second, older copy under a transitive parent. If both ship and the second version is affected, record partial and request evidence for the remaining path. If the runtime inventory excludes it, document the artifact identity and evaluate build exposure separately. Record reachability and any VEX justification independently. A license disposition does not resolve an advisory.

## Research basis and local decisions

| Reference | Application in this project |
| --- | --- |
| [OWASP secure code review](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Code_Review_Cheat_Sheet.html) | Require context, evidence in committed code and regression review. |
| [Checkmarx SAST triage](https://docs.checkmarx.com/en/34965-338662-triaging-sast-results.html) | Separate analyst disposition from the evidence of a correction. |
| [Checkmarx reachability](https://docs.checkmarx.com/en/34965-793856-version-3-66---september-6%2C-2026.html) | Keep unsupported, pending, failed and undetected outcomes distinct. |
| [GitHub dependency graph](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/enable-dependency-graph) | Reconcile declarations with resolved and build-derived inventories. |
| [CycloneDX SBOM guide](https://www.cyclonedx.org/guides/OWASP_CycloneDX-Authoritative-Guide-to-SBOM-en.pdf) | Treat product-specific impact assertions separately from package identity. |

The mandatory fields, conservative severity mapping and hold rules are project choices. These references do not prescribe this particular closure policy.
