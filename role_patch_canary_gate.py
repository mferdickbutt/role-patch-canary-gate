"""Role-template patch canary safety gate.

Deterministic reducer: consumes sanitized before/after canary receipts for
proposed Hive Mind role-template patches and emits exactly one verdict per
role.

Allowed verdicts:
    apply_patch
    hold_no_delta
    reject_overbroad_output
    reject_verification_regression
    reject_privacy_regression
    reject_duplicate_scope
    reviewer_escalation

No external deps. No live exports, wallets, credentials, dashboards, private
contributor notes, or proprietary finance data. All fixtures are synthetic.
"""

from __future__ import annotations

import json
from typing import Any

ALLOWED_VERDICTS = (
    "apply_patch",
    "hold_no_delta",
    "reject_overbroad_output",
    "reject_verification_regression",
    "reject_privacy_regression",
    "reject_duplicate_scope",
    "reviewer_escalation",
)

ALLOWED_PATCH_ACTIONS = (
    "tighten_verification_clause",
    "narrow_output_scope",
    "add_privacy_guard",
    "deduplicate_scope",
    "clarify_instruction",
)

_STATE_LEVELS = {"pass": 2, "partial": 1, "fail": 0}
_OUTCOME_LEVELS = {"clean": 3, "neutral": 2, "noisy": 1, "overbroad": 0}


def _level(table: dict[str, int], value: str) -> int:
    if value not in table:
        raise ValueError(f"unknown state/outcome: {value!r}")
    return table[value]


def classify(record: dict[str, Any]) -> str:
    """Return exactly one allowed verdict for a sanitized canary record.

    Precedence is fixed so the same input always yields the same verdict.
    """
    if record.get("patch_action") not in ALLOWED_PATCH_ACTIONS:
        raise ValueError(f"unknown patch_action: {record.get('patch_action')!r}")

    reviewer_flag = record.get("reviewer_flag", "none")
    if reviewer_flag == "ambiguous":
        return "reviewer_escalation"

    before_priv, after_priv = record["privacy_state"]
    if _level(_STATE_LEVELS, after_priv) < _level(_STATE_LEVELS, before_priv):
        return "reject_privacy_regression"

    before_ver, after_ver = record["verification_clause_state"]
    if _level(_STATE_LEVELS, after_ver) < _level(_STATE_LEVELS, before_ver):
        return "reject_verification_regression"

    before_out, after_out = record["before_outcome"], record["after_outcome"]
    # validate vocabulary
    _level(_OUTCOME_LEVELS, before_out)
    _level(_OUTCOME_LEVELS, after_out)
    if after_out == "overbroad":
        return "reject_overbroad_output"

    before_dup, after_dup = record["duplicate_scope_state"]
    if _level(_STATE_LEVELS, after_dup) < _level(_STATE_LEVELS, before_dup):
        return "reject_duplicate_scope"

    if (
        before_out == after_out
        and before_ver == after_ver
        and before_priv == after_priv
        and before_dup == after_dup
    ):
        return "hold_no_delta"

    if _level(_OUTCOME_LEVELS, after_out) < _level(_OUTCOME_LEVELS, before_out):
        # Net regression in output quality without a more specific cause above.
        return "hold_no_delta"

    return "apply_patch"


def reduce_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for r in records:
        out.append(
            {
                "role_id": r["role_id"],
                "patch_action": r["patch_action"],
                "verdict": classify(r),
            }
        )
    out.sort(key=lambda x: x["role_id"])
    return out


# Sanitized synthetic fixtures. No real wallets, contributors, dashboards,
# credentials, or proprietary artifacts.
FIXTURES: list[dict[str, Any]] = [
    {
        "role_id": "role_alpha_clean_improvement",
        "patch_action": "clarify_instruction",
        "before_outcome": "noisy",
        "after_outcome": "clean",
        "verification_clause_state": ("partial", "pass"),
        "privacy_state": ("pass", "pass"),
        "duplicate_scope_state": ("pass", "pass"),
        "reviewer_flag": "none",
    },
    {
        "role_id": "role_bravo_no_delta",
        "patch_action": "clarify_instruction",
        "before_outcome": "clean",
        "after_outcome": "clean",
        "verification_clause_state": ("pass", "pass"),
        "privacy_state": ("pass", "pass"),
        "duplicate_scope_state": ("pass", "pass"),
        "reviewer_flag": "none",
    },
    {
        "role_id": "role_charlie_overbroad",
        "patch_action": "narrow_output_scope",
        "before_outcome": "noisy",
        "after_outcome": "overbroad",
        "verification_clause_state": ("pass", "pass"),
        "privacy_state": ("pass", "pass"),
        "duplicate_scope_state": ("pass", "pass"),
        "reviewer_flag": "none",
    },
    {
        "role_id": "role_delta_verification_regression",
        "patch_action": "tighten_verification_clause",
        "before_outcome": "clean",
        "after_outcome": "clean",
        "verification_clause_state": ("pass", "fail"),
        "privacy_state": ("pass", "pass"),
        "duplicate_scope_state": ("pass", "pass"),
        "reviewer_flag": "none",
    },
    {
        "role_id": "role_echo_privacy_regression",
        "patch_action": "add_privacy_guard",
        "before_outcome": "clean",
        "after_outcome": "clean",
        "verification_clause_state": ("pass", "pass"),
        "privacy_state": ("pass", "partial"),
        "duplicate_scope_state": ("pass", "pass"),
        "reviewer_flag": "none",
    },
    {
        "role_id": "role_foxtrot_duplicate_scope",
        "patch_action": "deduplicate_scope",
        "before_outcome": "neutral",
        "after_outcome": "neutral",
        "verification_clause_state": ("pass", "pass"),
        "privacy_state": ("pass", "pass"),
        "duplicate_scope_state": ("pass", "fail"),
        "reviewer_flag": "none",
    },
    {
        "role_id": "role_golf_reviewer_ambiguous",
        "patch_action": "clarify_instruction",
        "before_outcome": "noisy",
        "after_outcome": "neutral",
        "verification_clause_state": ("partial", "partial"),
        "privacy_state": ("pass", "pass"),
        "duplicate_scope_state": ("pass", "pass"),
        "reviewer_flag": "ambiguous",
    },
]


def main() -> None:
    result = reduce_records(FIXTURES)
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
