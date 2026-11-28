"""Isolated diagnostic proposal; no workflow, network, render or approval changes."""
from copy import deepcopy

RECIPE = dict(source_recipe="tools/artvision_spilliaert_v1_owner_style.py", source_launch="queue/artvision_spilliaert_v11_fix_launch_20261122.json", source_workflow=".github/workflows/artvision-spilliaert-v11-design-fix.yml")
STATUS = "SOURCE_RECIPE_LOCATED_EXPORT_UNVERIFIED"
ACTION = "VERIFY_EXISTING_V11_RUN_AND_ARTIFACT_BEFORE_REMAKE"

def old_transition(case):
    case.update(**RECIPE, next_action=ACTION, status=STATUS)
    return case

def proposed_transition(case):
    """Only fill missing recipe metadata; never infer or overwrite decision state."""
    result = deepcopy(case)
    for key, value in RECIPE.items():
        if key not in result:
            result[key] = value
    return result

def test():
    fixtures = [
        {"status": STATUS, "next_action": ACTION},
        {"status": "EXPORT_LOCATED_REVIEW_PENDING", "next_action": "INSPECT_RENDER", "artifact_id": 123},
        {"status": "BLOCKED_RIGHTS", "next_action": "VERIFY_LICENSE"},
        {"status": "UNKNOWN_FUTURE_STATE", "next_action": "MANUAL_REVIEW"},
        {"status": STATUS, "next_action": "NEW_EVIDENCE_CHECK", "source_recipe": "verified/other.py"},
        {"status": "ARTISTIC_REVIEW_PENDING", "next_action": "LISTEN", "diagnostic_findings": [{"id": "test"}]},
    ]
    old_failures = 0
    for original in fixtures:
        before = deepcopy(original)
        old = old_transition(deepcopy(original))
        old_failures += any(old.get(k) != v for k, v in original.items())
        candidate = proposed_transition(original)
        assert original == before, "input mutated"
        assert all(candidate.get(k) == v for k, v in original.items()), "evidence overwritten"
        assert all(k in candidate for k in RECIPE), "metadata missing"
        assert proposed_transition(candidate) == candidate, "not idempotent"
    assert old_failures == 5
    print(f"STATE_REGRESSION old_failures={old_failures}/{len(fixtures)} candidate_pass={len(fixtures)}/{len(fixtures)}; fixtures only, no live integration")

if __name__ == "__main__":
    test()
