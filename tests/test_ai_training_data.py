from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from recommender.database.base import Base
from recommender.database.models import (
    CodingProblem,
    PlatformAccount,
    ProblemAttempt,
    User,
)
from recommender.database.platform_profile_models import PlatformProfileSnapshot
from recommender.ai_agent.service import _attempt_training_rows


def _session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return engine, Session(engine)


def _user_and_account(db, platform):
    user = User(
        username="learner",
        email="learner@example.com",
        password_hash="not-a-real-password-hash",
    )
    db.add(user)
    db.flush()
    account = PlatformAccount(
        user_id=user.id,
        platform=platform,
        platform_username=f"{platform}-learner",
        is_active=True,
        is_verified=True,
    )
    db.add(account)
    db.flush()
    return user, account


def test_codeforces_complete_history_contributes_solved_and_negative_labels():
    engine, db = _session()
    try:
        user, account = _user_and_account(db, "codeforces")
        solved = CodingProblem(
            platform="codeforces",
            external_problem_id="1900-A",
            title="Solved problem",
            difficulty="Easy",
        )
        unsolved = CodingProblem(
            platform="codeforces",
            external_problem_id="1900-B",
            title="Attempted problem",
            difficulty="Medium",
        )
        db.add_all([solved, unsolved])
        db.flush()
        db.add(PlatformProfileSnapshot(
            platform_account_id=account.id,
            metrics={
                "history_complete": True,
                "per_problem_outcomes": [
                    {
                        "external_problem_id": "1900-A",
                        "status": "solved",
                        "submission_count": 2,
                    },
                    {
                        "external_problem_id": "1900-B",
                        "status": "attempted_not_solved",
                        "submission_count": 3,
                    },
                ],
            },
        ))
        db.commit()

        features, labels, details = _attempt_training_rows(db, user.id)

        assert labels == [1, 0]
        assert [item["source"] for item in details] == [
            "codeforces_submission_history",
            "codeforces_submission_history",
        ]
        assert all(len(row) == 6 for row in features)
    finally:
        db.close()
        engine.dispose()


def test_partial_codeforces_history_never_creates_negative_labels():
    engine, db = _session()
    try:
        user, account = _user_and_account(db, "codeforces")
        solved = CodingProblem(
            platform="codeforces",
            external_problem_id="2000-A",
            title="Accepted",
            difficulty="Easy",
        )
        unknown = CodingProblem(
            platform="codeforces",
            external_problem_id="2000-B",
            title="No accepted submission in partial scan",
            difficulty="Medium",
        )
        db.add_all([solved, unknown])
        db.flush()
        db.add(PlatformProfileSnapshot(
            platform_account_id=account.id,
            metrics={
                "history_complete": False,
                "per_problem_outcomes": [
                    {
                        "external_problem_id": "2000-A",
                        "status": "solved",
                        "submission_count": 1,
                    },
                    {
                        "external_problem_id": "2000-B",
                        "status": "attempted_unknown",
                        "submission_count": 2,
                    },
                ],
            },
        ))
        db.commit()

        _, labels, details = _attempt_training_rows(db, user.id)

        assert labels == [1]
        assert len(details) == 1
    finally:
        db.close()
        engine.dispose()


def test_leetcode_recent_accepted_history_is_positive_only_and_slug_matched():
    engine, db = _session()
    try:
        user, account = _user_and_account(db, "leetcode")
        problem = CodingProblem(
            platform="leetcode",
            external_problem_id="1",
            title="Two Sum",
            problem_url="https://leetcode.com/problems/two-sum/",
            difficulty="Easy",
        )
        db.add(problem)
        db.flush()
        db.add(PlatformProfileSnapshot(
            platform_account_id=account.id,
            metrics={
                "history_complete": False,
                "recent_accepted_problems": [
                    {
                        "title_slug": "two-sum",
                        "status": "solved",
                    },
                    {
                        "title_slug": "not-in-catalogue",
                        "status": "solved",
                    },
                ],
            },
        ))
        db.commit()

        _, labels, details = _attempt_training_rows(db, user.id)

        assert labels == [1]
        assert details[0]["source"] == "leetcode_recent_accepted"
        assert details[0]["external_problem_id"] == "1"
    finally:
        db.close()
        engine.dispose()


def test_apr_attempt_takes_precedence_over_external_duplicate():
    engine, db = _session()
    try:
        user, account = _user_and_account(db, "codeforces")
        problem = CodingProblem(
            platform="codeforces",
            external_problem_id="3000-A",
            title="APR recorded problem",
            difficulty="Easy",
        )
        db.add(problem)
        db.flush()
        db.add(ProblemAttempt(
            user_id=user.id,
            problem_id=problem.id,
            platform_account_id=account.id,
            is_solved=True,
            attempts_count=1,
        ))
        db.add(PlatformProfileSnapshot(
            platform_account_id=account.id,
            metrics={
                "history_complete": True,
                "per_problem_outcomes": [
                    {
                        "external_problem_id": "3000-A",
                        "status": "attempted_not_solved",
                        "submission_count": 2,
                    },
                ],
            },
        ))
        db.commit()

        _, labels, details = _attempt_training_rows(db, user.id)

        assert labels == [1]
        assert len(details) == 1
        assert details[0]["source"] == "apr_attempt"
    finally:
        db.close()
        engine.dispose()



def test_unverified_external_account_is_excluded_from_model_training():
    engine, db = _session()
    try:
        user, account = _user_and_account(db, "codeforces")
        account.is_verified = False
        problem = CodingProblem(
            platform="codeforces",
            external_problem_id="4000-A",
            title="Unverified account problem",
            difficulty="Easy",
        )
        db.add(problem)
        db.flush()
        db.add(PlatformProfileSnapshot(
            platform_account_id=account.id,
            metrics={
                "history_complete": True,
                "per_problem_outcomes": [
                    {
                        "external_problem_id": "4000-A",
                        "status": "solved",
                        "submission_count": 1,
                    },
                ],
            },
        ))
        db.commit()

        _, labels, details = _attempt_training_rows(db, user.id)

        assert labels == []
        assert details == []
    finally:
        db.close()
        engine.dispose()
