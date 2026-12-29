from recommender.integrations.codeforces.service import (
    _summarize_problem_outcomes,
)


def _submission(
    submission_id: int,
    verdict: str,
    *,
    timestamp: int,
    contest_id: int = 1900,
    problem_index: str = "A",
) -> dict:
    return {
        "id": submission_id,
        "creationTimeSeconds": timestamp,
        "verdict": verdict,
        "problem": {
            "contestId": contest_id,
            "index": problem_index,
            "name": f"Problem {problem_index}",
            "rating": 800,
            "tags": ["implementation"],
        },
    }


def test_accepted_submission_is_a_solved_outcome_even_when_scan_is_partial():
    outcomes = _summarize_problem_outcomes(
        [
            _submission(1, "WRONG_ANSWER", timestamp=100),
            _submission(2, "OK", timestamp=200),
        ],
        history_complete=False,
    )

    assert len(outcomes) == 1
    assert outcomes[0]["status"] == "solved"
    assert outcomes[0]["accepted"] is True
    assert outcomes[0]["submission_count"] == 2
    assert outcomes[0]["first_submission_at"] == 100
    assert outcomes[0]["last_submission_at"] == 200


def test_no_accepted_submission_is_not_solved_only_after_complete_scan():
    outcomes = _summarize_problem_outcomes(
        [_submission(1, "WRONG_ANSWER", timestamp=100)],
        history_complete=True,
    )

    assert outcomes[0]["status"] == "attempted_not_solved"


def test_partial_scan_keeps_non_accepted_problem_unknown():
    outcomes = _summarize_problem_outcomes(
        [_submission(1, "WRONG_ANSWER", timestamp=100)],
        history_complete=False,
    )

    assert outcomes[0]["status"] == "attempted_unknown"


def test_problem_without_stable_codeforces_identity_is_ignored():
    outcomes = _summarize_problem_outcomes(
        [{
            "id": 1,
            "verdict": "OK",
            "creationTimeSeconds": 100,
            "problem": {"name": "Unidentified problem"},
        }],
        history_complete=True,
    )

    assert outcomes == []
