from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from recommender.ai_agent.service import get_user_solved_problem_ids
from recommender.database.base import Base
from recommender.database.models import (
    CodingProblem,
    PlatformAccount,
    ProblemAttempt,
    ProblemTopic,
    Topic,
    User,
    UserPreference,
)
from recommender.database.platform_profile_models import PlatformProfileSnapshot
from recommender.planner.service import generate_daily_plan
from recommender.recommendations.service import get_difficulty_recommendations


def _setup():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = Session(engine)

    user = User(
        username="solved-filter-user",
        email="solved-filter@example.com",
        password_hash="test-only",
    )
    topic = Topic(name="Arrays", description="Array fundamentals")
    db.add_all([user, topic])
    db.flush()

    apr_solved = CodingProblem(
        platform="codeforces",
        external_problem_id="5000-A",
        title="APR solved",
        difficulty="Easy",
    )
    apr_unsolved = CodingProblem(
        platform="codeforces",
        external_problem_id="5000-B",
        title="APR unsolved",
        difficulty="Easy",
    )
    platform_solved = CodingProblem(
        platform="codeforces",
        external_problem_id="5000-C",
        title="Platform solved",
        difficulty="Easy",
    )
    db.add_all([apr_solved, apr_unsolved, platform_solved])
    db.flush()

    db.add_all([
        ProblemTopic(problem_id=apr_solved.id, topic_id=topic.id),
        ProblemTopic(problem_id=apr_unsolved.id, topic_id=topic.id),
        ProblemTopic(problem_id=platform_solved.id, topic_id=topic.id),
        ProblemAttempt(
            user_id=user.id,
            problem_id=apr_solved.id,
            is_solved=True,
            attempts_count=1,
        ),
        ProblemAttempt(
            user_id=user.id,
            problem_id=apr_unsolved.id,
            is_solved=False,
            attempts_count=2,
        ),
    ])

    account = PlatformAccount(
        user_id=user.id,
        platform="codeforces",
        platform_username="solved-filter-user",
        is_active=True,
        is_verified=True,
    )
    db.add(account)
    db.flush()
    db.add(PlatformProfileSnapshot(
        platform_account_id=account.id,
        metrics={
            "history_complete": False,
            "per_problem_outcomes": [
                {
                    "external_problem_id": "5000-C",
                    "status": "solved",
                    "submission_count": 1,
                },
                {
                    "external_problem_id": "5000-B",
                    "status": "attempted_unknown",
                    "submission_count": 2,
                },
            ],
        },
    ))
    db.add(UserPreference(user_id=user.id, daily_goal_minutes=50))
    db.commit()
    return engine, db, user, apr_solved, apr_unsolved, platform_solved


def test_confirmed_solved_set_includes_apr_and_verified_external_history_only():
    engine, db, user, apr_solved, apr_unsolved, platform_solved = _setup()
    try:
        solved_ids = get_user_solved_problem_ids(db, user.id)

        assert apr_solved.id in solved_ids
        assert platform_solved.id in solved_ids
        assert apr_unsolved.id not in solved_ids
    finally:
        db.close()
        engine.dispose()


def test_problem_recommendations_exclude_solved_but_keep_unsolved_attempts():
    engine, db, user, apr_solved, apr_unsolved, platform_solved = _setup()
    try:
        recommendations = get_difficulty_recommendations(
            db=db,
            user_id=user.id,
            limit=20,
        )
        recommended_ids = {
            problem.id
            for topic in recommendations
            for problem in topic["problems"]
        }

        assert apr_solved.id not in recommended_ids
        assert platform_solved.id not in recommended_ids
        assert apr_unsolved.id in recommended_ids
    finally:
        db.close()
        engine.dispose()


def test_daily_planner_excludes_solved_but_keeps_unsolved_attempts():
    engine, db, user, apr_solved, apr_unsolved, platform_solved = _setup()
    try:
        plan = generate_daily_plan(db=db, user_id=user.id)
        planned_ids = {problem["problem_id"] for problem in plan["problems"]}

        assert apr_solved.id not in planned_ids
        assert platform_solved.id not in planned_ids
        assert apr_unsolved.id in planned_ids
    finally:
        db.close()
        engine.dispose()


def test_unverified_platform_history_does_not_mark_catalogue_problems_solved():
    engine, db, user, _, _, platform_solved = _setup()
    try:
        account = db.query(PlatformAccount).filter_by(user_id=user.id).one()
        account.is_verified = False
        db.commit()

        solved_ids = get_user_solved_problem_ids(db, user.id)

        assert platform_solved.id not in solved_ids
    finally:
        db.close()
        engine.dispose()

def test_leetcode_recent_accepted_slug_excludes_exact_catalogue_problem():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = Session(engine)
    try:
        user = User(
            username="leetcode-solved-user",
            email="leetcode-solved@example.com",
            password_hash="test-only",
        )
        db.add(user)
        db.flush()
        problem = CodingProblem(
            platform="leetcode",
            external_problem_id="1",
            title="Two Sum",
            problem_url="https://leetcode.com/problems/two-sum/",
            difficulty="Easy",
        )
        account = PlatformAccount(
            user_id=user.id,
            platform="leetcode",
            platform_username="leetcode-solved-user",
            is_active=True,
            is_verified=True,
        )
        db.add_all([problem, account])
        db.flush()
        db.add(PlatformProfileSnapshot(
            platform_account_id=account.id,
            metrics={
                "recent_accepted_problems": [
                    {"title_slug": "two-sum", "status": "solved"},
                    {"title_slug": "not-in-catalogue", "status": "solved"},
                ],
            },
        ))
        db.commit()

        solved_ids = get_user_solved_problem_ids(db, user.id)

        assert problem.id in solved_ids
    finally:
        db.close()
        engine.dispose()
