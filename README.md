# Role Patch Canary Safety Gate

A self-contained Python reducer that consumes sanitized before/after canary
receipts for proposed role-template patches and emits exactly **one** safety
verdict per role.

This is a deterministic gate: same input → same verdict, every time. It is
designed to be auditable, dependency-free, and safe to run in any environment.

## Allowed verdicts

The reducer emits exactly one of the following per record:

| Verdict | Meaning |
|---|---|
| `apply_patch` | Patch is safe to apply; at least one dimension improved and nothing regressed. |
| `hold_no_delta` | No measurable change, or a net output regression that doesn't match a named reject category. Conservative hold. |
| `reject_overbroad_output` | Post-patch outcome is `overbroad`. |
| `reject_verification_regression` | Verification-clause state dropped. |
| `reject_privacy_regression` | Privacy state dropped. |
| `reject_duplicate_scope` | Duplicate-scope state dropped. |
| `reviewer_escalation` | Reviewer flagged the canary as ambiguous; human decides. |

## Precedence

Rules are evaluated in this fixed order; the first match wins:

1. `reviewer_flag == "ambiguous"` → `reviewer_escalation`
2. Privacy regression → `reject_privacy_regression`
3. Verification regression → `reject_verification_regression`
4. `after_outcome == "overbroad"` → `reject_overbroad_output`
5. Duplicate-scope regression → `reject_duplicate_scope`
6. No field changed → `hold_no_delta`
7. Output regressed without a named cause → `hold_no_delta`
8. Otherwise → `apply_patch`

The ordering encodes policy: privacy is checked before verification, and
unclassified regressions hold rather than apply.

## Record shape

Each input record is a dict with these fields:

```python
{
    "role_id": str,
    "patch_action": str,                       # one of ALLOWED_PATCH_ACTIONS
    "before_outcome": str,                     # clean | neutral | noisy | overbroad
    "after_outcome":  str,                     # same vocabulary
    "verification_clause_state": (before, after),  # pass | partial | fail
    "privacy_state":             (before, after),  # pass | partial | fail
    "duplicate_scope_state":     (before, after),  # pass | partial | fail
    "reviewer_flag": str,                      # none | ambiguous
}
```

Unknown values in any closed vocabulary cause the reducer to raise
`ValueError`. There is no silent fallback — upstream bugs should not be
masked by an automatic verdict.

## Running

```sh
python3 role_patch_canary_gate.py
```

Output is stable JSON with sorted keys and records sorted by `role_id`. No
external services, no network, no credentials, no filesystem writes.

Requires Python 3.9+ (uses PEP 585 generics in type hints).

## Fixtures

Seven embedded synthetic fixtures exercise every allowed verdict:

| `role_id` | Expected verdict |
|---|---|
| `role_alpha_clean_improvement` | `apply_patch` |
| `role_bravo_no_delta` | `hold_no_delta` |
| `role_charlie_overbroad` | `reject_overbroad_output` |
| `role_delta_verification_regression` | `reject_verification_regression` |
| `role_echo_privacy_regression` | `reject_privacy_regression` |
| `role_foxtrot_duplicate_scope` | `reject_duplicate_scope` |
| `role_golf_reviewer_ambiguous` | `reviewer_escalation` |

## Data hygiene

All fixtures are synthetic. The repo contains no wallets, contributor
identities, private notes, dashboards, credentials, proprietary finance
data, or live exports. Role IDs use NATO phonetic placeholders to make
their synthetic nature obvious.

## License

MIT
