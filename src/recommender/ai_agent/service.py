"""Per-user AI analysis with durable, evidence-based training data.

Training uses the authenticated user's APR attempts plus eligible per-problem
outcomes from supported public platform history. Aggregate profile counts and
missing records are never interpreted as per-problem solved/unsolved labels.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import func, inspect, or_, select
from sqlalchemy.orm import Session

from recommender.database.models import (
    AIPersonalModel,
    CodingProblem,
    PlatformAccount,
    PlatformStatistic,
    ProblemAttempt,
    ProblemTopic,
    Topic,
    TopicMastery,
)
from recommender.database.platform_profile_models import PlatformProfileSnapshot
from recommender.ai_agent.model_artifact import (
    FEATURE_SCHEMA_VERSION,
    PortableRandomForest,
    serialize_forest,
    training_fingerprint,
)

PLATFORMS = ("leetcode", "codeforces", "codechef", "hackerrank")
DIFFICULTY_VALUE = {"easy": 1.0, "medium": 2.0, "hard": 3.0}
PLATFORM_VALUE = {name: float(index + 1) for index, name in enumerate(PLATFORMS)}


def _utc(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()


def _artifact_table_exists(db: Session) -> bool:
    """Return whether the optional persisted-model table exists."""
    return inspect(db.get_bind()).has_table(AIPersonalModel.__tablename__)


def _get_saved_model(db: Session, user_id: UUID) -> AIPersonalModel | None:
    """Load a saved model only when its optional table is deployed."""
    if not _artifact_table_exists(db):
        return None
    return db.scalar(
        select(AIPersonalModel).where(AIPersonalModel.user_id == user_id)
    )


def _latest_profile_snapshot(
    db: Session, account_id: UUID
) -> PlatformProfileSnapshot | None:
    return db.scalar(
        select(PlatformProfileSnapshot)
        .where(PlatformProfileSnapshot.platform_account_id == account_id)
        .order_by(PlatformProfileSnapshot.fetched_at.desc())
        .limit(1)
    )


def get_user_solved_problem_ids(db: Session, user_id: UUID) -> set[UUID]:
    """Return catalogue problem IDs with a confirmed solved outcome for this user.

    APR solved attempts are authoritative. External history is included only
    from active, ownership-verified accounts and only for exact catalogue
    identity matches: Codeforces external problem IDs and LeetCode title slugs.
    Aggregate profile counts and incomplete/unknown outcomes are never used.
    """
    solved_ids = set(
        db.scalars(
            select(ProblemAttempt.problem_id).where(
                ProblemAttempt.user_id == user_id,
                ProblemAttempt.is_solved.is_(True),
            )
        ).all()
    )

    accounts = db.scalars(
        select(PlatformAccount).where(
            PlatformAccount.user_id == user_id,
            PlatformAccount.is_active.is_(True),
            PlatformAccount.is_verified.is_(True),
        )
    ).all()

    codeforces_ids: set[str] = set()
    leetcode_slugs: set[str] = set()

    for account in accounts:
        platform = (account.platform or "").strip().lower()
        snapshot = _latest_profile_snapshot(db, account.id)
        if snapshot is None:
            continue
        metrics = snapshot.metrics or {}

        if platform == "codeforces":
            outcomes = metrics.get("per_problem_outcomes") or []
            if isinstance(outcomes, list):
                codeforces_ids.update(
                    str(item["external_problem_id"])
                    for item in outcomes
                    if isinstance(item, dict)
                    and item.get("status") == "solved"
                    and item.get("external_problem_id") is not None
                )
        elif platform == "leetcode":
            recent = metrics.get("recent_accepted_problems") or []
            if isinstance(recent, list):
                leetcode_slugs.update(
                    str(item["title_slug"])
                    for item in recent
                    if isinstance(item, dict) and item.get("title_slug")
                )

    # Query by exact external ID in bounded chunks to avoid oversized
    # parameter lists on SQLite and other databases with bind limits.
    codeforces_values = sorted(codeforces_ids)
    for offset in range(0, len(codeforces_values), 500):
        chunk = codeforces_values[offset:offset + 500]
        solved_ids.update(
            db.scalars(
                select(CodingProblem.id).where(
                    func.lower(CodingProblem.platform) == "codeforces",
                    CodingProblem.external_problem_id.in_(chunk),
                )
            ).all()
        )

    if leetcode_slugs:
        slug_conditions = [
            CodingProblem.problem_url.ilike(f"%/problems/{slug}/%")
            for slug in leetcode_slugs
        ]
        leetcode_problems = db.scalars(
            select(CodingProblem.id).where(
                func.lower(CodingProblem.platform) == "leetcode",
                CodingProblem.problem_url.is_not(None),
                or_(*slug_conditions),
            )
        ).all()
        solved_ids.update(leetcode_problems)

    return solved_ids


def _platform_overview(db: Session, user_id: UUID) -> list[dict[str, Any]]:
    accounts = db.scalars(
        select(PlatformAccount)
        .where(PlatformAccount.user_id == user_id)
        .order_by(PlatformAccount.platform)
    ).all()
    result: list[dict[str, Any]] = []

    for account in accounts:
        platform = account.platform.strip().lower()
        snapshot = _latest_profile_snapshot(db, account.id)
        row: dict[str, Any] = {
            "platform": platform,
            "username": account.platform_username,
            "connected": bool(account.is_active),
            "verified": bool(account.is_verified),
            "last_synced_at": _utc(account.last_synced_at),
            "snapshot_at": _utc(snapshot.fetched_at) if snapshot else None,
            "total_solved_reported": snapshot.total_solved if snapshot else None,
            "submissions_scanned": snapshot.submissions_scanned if snapshot else None,
            "accepted_submissions": snapshot.accepted_submissions if snapshot else None,
            "current_rating": snapshot.current_rating if snapshot else None,
            "data_availability": "profile_not_synced" if snapshot is None else "profile_snapshot_available",
            "problem_history": "not_persisted",
            "coverage_notes": [],
        }

        if not account.is_verified:
            row["coverage_notes"].append(
                "This platform account is not ownership-verified. Its public profile data can be displayed, but its per-problem history is excluded from model training."
            )

        if platform == "leetcode":
            stat = db.scalar(
                select(PlatformStatistic)
                .where(PlatformStatistic.platform_account_id == account.id)
                .order_by(PlatformStatistic.fetched_at.desc())
                .limit(1)
            )
            if stat is not None:
                row.update({
                    "snapshot_at": _utc(stat.fetched_at),
                    "total_solved_reported": stat.total_solved,
                    "easy_solved": stat.easy_solved,
                    "medium_solved": stat.medium_solved,
                    "hard_solved": stat.hard_solved,
                    "total_questions": stat.total_questions,
                    "global_ranking": stat.global_ranking,
                    "current_rating": stat.contest_rating,
                    "data_availability": "aggregate_statistics_available",
                })
            recent_accepted = (
                (snapshot.metrics or {}).get("recent_accepted_problems") or []
                if snapshot is not None else []
            )
            if recent_accepted:
                row["problem_history"] = "partial_recent_accepted_only"
                row["recent_accepted_problem_count"] = len(recent_accepted)
                row["coverage_notes"].append(
                    "The public LeetCode endpoint provides at most 20 recent accepted submissions. This is partial positive-only history; older solves and failed submissions are not available from this public query."
                )
            else:
                row["coverage_notes"].append(
                    "LeetCode aggregate statistics are available, but no recent per-problem accepted history was returned by the current sync."
                )
        elif platform == "codeforces" and snapshot is not None:
            metrics = snapshot.metrics or {}
            row["history_scan_complete"] = metrics.get("history_complete")
            row["scan_limit"] = metrics.get("scan_limit")
            outcomes = metrics.get("per_problem_outcomes") or []
            counts = metrics.get("per_problem_outcome_counts") or {}
            row["problem_history"] = (
                "complete_per_problem_outcomes"
                if metrics.get("history_complete") is True
                else "partial_per_problem_outcomes"
            )
            row["per_problem_records"] = len(outcomes)
            row["per_problem_solved"] = int(counts.get("solved", 0))
            row["per_problem_attempted_not_solved"] = int(
                counts.get("attempted_not_solved", 0)
            )
            row["per_problem_attempted_unknown"] = int(
                counts.get("attempted_unknown", 0)
            )
            row["coverage_notes"].append(
                "Per-problem submission summaries are now retained for the scanned Codeforces history. Only accepted submissions are positive solved labels."
            )
            if metrics.get("history_complete") is not True:
                row["coverage_notes"].append(
                    "The Codeforces scan was capped or incomplete. Problems without an accepted submission in this scan remain attempted/unknown, not unsolved."
                )
            else:
                row["coverage_notes"].append(
                    "A problem with scanned submissions but no accepted verdict is marked attempted_not_solved because the available submission history was fully scanned."
                )
        elif platform == "codechef":
            row["coverage_notes"].append(
                "The current integration stores profile and contest aggregates, not a complete per-problem accepted history."
            )
        elif platform == "hackerrank" and snapshot is not None:
            metrics = snapshot.metrics or {}
            row["recent_challenges_available"] = bool(metrics.get("recent_challenges"))
            row["submission_history_available"] = bool(metrics.get("submission_history"))
            row["coverage_notes"].append(
                "HackerRank submission history and recent challenges are retained as profile metrics; completeness and per-problem solved status are not guaranteed."
            )

        result.append(row)

    return result


def _attempt_training_rows(
    db: Session, user_id: UUID
) -> tuple[list[list[float]], list[int], list[dict[str, Any]]]:
    """Build labels from APR attempts and safely mapped external outcomes.

    Codeforces negatives require an explicitly complete history scan. LeetCode
    contributes only recent accepted positives. Both sources must map to a
    known catalogue problem; incomplete or absent records are never negatives.
    """
    attempts = db.execute(
        select(ProblemAttempt, CodingProblem)
        .join(CodingProblem, CodingProblem.id == ProblemAttempt.problem_id)
        .where(ProblemAttempt.user_id == user_id)
        .order_by(ProblemAttempt.attempted_at.asc(), ProblemAttempt.id.asc())
    ).all()

    problem_ids = list({problem.id for _, problem in attempts})
    topic_rows = (
        db.execute(
            select(ProblemTopic.problem_id, Topic.name)
            .join(Topic, Topic.id == ProblemTopic.topic_id)
            .where(
                ProblemTopic.problem_id.in_(problem_ids),
                Topic.name != "Admin Permission Test",
            )
        ).all()
        if problem_ids else []
    )
    topics_by_problem: dict[UUID, list[str]] = {}
    for problem_id, topic_name in topic_rows:
        topics_by_problem.setdefault(problem_id, []).append(topic_name)

    def load_topics_for_problems(problems: list[CodingProblem]) -> None:
        missing_ids = [
            problem.id for problem in problems
            if problem.id not in topics_by_problem
        ]
        if not missing_ids:
            return
        rows = db.execute(
            select(ProblemTopic.problem_id, Topic.name)
            .join(Topic, Topic.id == ProblemTopic.topic_id)
            .where(
                ProblemTopic.problem_id.in_(missing_ids),
                Topic.name != "Admin Permission Test",
            )
        ).all()
        for problem_id in missing_ids:
            topics_by_problem[problem_id] = []
        for problem_id, topic_name in rows:
            topics_by_problem[problem_id].append(topic_name)

    mastery_rows = db.execute(
        select(TopicMastery, Topic.name)
        .join(Topic, Topic.id == TopicMastery.topic_id)
        .where(TopicMastery.user_id == user_id)
    ).all()
    mastery_by_name = {
        name: float(mastery.mastery_score or 0.0)
        for mastery, name in mastery_rows
        if name != "Admin Permission Test"
    }

    features: list[list[float]] = []
    labels: list[int] = []
    detail: list[dict[str, Any]] = []
    apr_problem_keys: set[tuple[str, str]] = set()

    def append_row(
        problem: CodingProblem,
        *,
        label: int,
        attempts_count: int,
        time_taken: float,
        source: str,
    ) -> None:
        topic_names = topics_by_problem.get(problem.id, [])
        topic_scores = [
            mastery_by_name[name]
            for name in topic_names
            if name in mastery_by_name
        ]
        avg_mastery = (
            sum(topic_scores) / len(topic_scores)
            if topic_scores else 0.0
        )
        platform = (problem.platform or "").strip().lower()
        features.append([
            DIFFICULTY_VALUE.get((problem.difficulty or "").lower(), 0.0),
            avg_mastery,
            float(len(topic_names)),
            float(max(1, attempts_count)),
            float(max(0.0, time_taken)),
            PLATFORM_VALUE.get(platform, 0.0),
        ])
        labels.append(int(label))
        detail.append({
            "platform": platform,
            "difficulty": problem.difficulty,
            "topic_names": list(topic_names),
            "is_solved": bool(label),
            "source": source,
            "external_problem_id": problem.external_problem_id,
        })

    for attempt, problem in attempts:
        platform = (problem.platform or "").strip().lower()
        apr_problem_keys.add((platform, problem.external_problem_id))
        append_row(
            problem,
            label=1 if attempt.is_solved else 0,
            attempts_count=attempt.attempts_count or 1,
            time_taken=float(attempt.time_taken_minutes or 0),
            source="apr_attempt",
        )

    # Use the latest snapshot per authenticated Codeforces account only.
    accounts = db.scalars(
        select(PlatformAccount).where(
            PlatformAccount.user_id == user_id,
            func.lower(PlatformAccount.platform) == "codeforces",
        )
    ).all()

    for account in accounts:
        if not account.is_verified:
            continue
        snapshot = _latest_profile_snapshot(db, account.id)
        if snapshot is None:
            continue
        metrics = snapshot.metrics or {}
        outcomes = metrics.get("per_problem_outcomes") or []
        if not isinstance(outcomes, list):
            continue

        valid_outcomes = [
            item for item in outcomes
            if isinstance(item, dict)
            and item.get("external_problem_id")
            and item.get("status") in {"solved", "attempted_not_solved"}
        ]
        external_ids = {
            str(item["external_problem_id"]) for item in valid_outcomes
        }
        if not external_ids:
            continue

        catalogue_rows = db.scalars(
            select(CodingProblem).where(
                func.lower(CodingProblem.platform) == "codeforces",
                CodingProblem.external_problem_id.in_(external_ids),
            )
        ).all()
        problems_by_external_id = {
            problem.external_problem_id: problem
            for problem in catalogue_rows
        }
        load_topics_for_problems(catalogue_rows)

        for outcome in valid_outcomes:
            external_id = str(outcome["external_problem_id"])
            problem = problems_by_external_id.get(external_id)
            if problem is None:
                continue
            if ("codeforces", external_id) in apr_problem_keys:
                continue

            # "attempted_not_solved" is written only by a complete scan.
            # Recheck that invariant before accepting the negative label.
            status = outcome.get("status")
            if status == "attempted_not_solved" and metrics.get("history_complete") is not True:
                continue

            append_row(
                problem,
                label=1 if status == "solved" else 0,
                attempts_count=int(outcome.get("submission_count") or 1),
                time_taken=0.0,
                source="codeforces_submission_history",
            )

    # LeetCode exposes only a small recent accepted-submission window on its
    # public GraphQL endpoint. Use these as positive-only examples when the
    # title slug maps exactly to a catalogue problem URL. Never infer negatives.
    leetcode_accounts = db.scalars(
        select(PlatformAccount).where(
            PlatformAccount.user_id == user_id,
            func.lower(PlatformAccount.platform) == "leetcode",
        )
    ).all()
    for account in leetcode_accounts:
        if not account.is_verified:
            continue
        snapshot = _latest_profile_snapshot(db, account.id)
        if snapshot is None:
            continue
        recent = (snapshot.metrics or {}).get("recent_accepted_problems") or []
        if not isinstance(recent, list):
            continue
        recent_slugs = {
            str(item.get("title_slug"))
            for item in recent
            if isinstance(item, dict) and item.get("title_slug")
        }
        if not recent_slugs:
            continue

        slug_conditions = [
            CodingProblem.problem_url.ilike(f"%/problems/{slug}/%")
            for slug in recent_slugs
        ]
        catalogue = db.scalars(
            select(CodingProblem).where(
                func.lower(CodingProblem.platform) == "leetcode",
                CodingProblem.problem_url.is_not(None),
                or_(*slug_conditions),
            )
        ).all()
        problems_by_slug = {
            problem.problem_url.rstrip("/").split("/")[-1]: problem
            for problem in catalogue
            if problem.problem_url
        }
        load_topics_for_problems(catalogue)
        for slug in recent_slugs:
            problem = problems_by_slug.get(slug)
            if problem is None:
                continue
            if ("leetcode", problem.external_problem_id) in apr_problem_keys:
                continue
            append_row(
                problem,
                label=1,
                attempts_count=1,
                time_taken=0.0,
                source="leetcode_recent_accepted",
            )

    return features, labels, detail


def _train_model(
    features: list[list[float]],
    labels: list[int],
    db: Session | None = None,
    user_id: UUID | None = None,
    *,
    persist: bool = True,
) -> dict[str, Any]:
    """Train, evaluate and optionally persist a user's JSON model artifact."""
    counts = Counter(labels)
    fingerprint = training_fingerprint(features, labels)
    result: dict[str, Any] = {
        "status": "insufficient_data",
        "algorithm": "RandomForestClassifier",
        "training_records": len(labels),
        "class_counts": {
            "not_solved": counts.get(0, 0),
            "solved": counts.get(1, 0),
        },
        "model_persisted": False,
        "note": (
            "The model requires at least 20 genuine outcome records and at "
            "least 5 examples of each class. No synthetic labels are created."
        ),
    }
    if len(labels) < 20 or min(counts.get(0, 0), counts.get(1, 0)) < 5:
        return result

    try:
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.metrics import balanced_accuracy_score, f1_score
        from sklearn.model_selection import train_test_split

        x_train, x_test, y_train, y_test = train_test_split(
            features,
            labels,
            test_size=0.25,
            random_state=42,
            stratify=labels,
        )
        evaluator = RandomForestClassifier(
            n_estimators=160,
            max_depth=6,
            min_samples_leaf=2,
            class_weight="balanced",
            random_state=42,
        )
        evaluator.fit(x_train, y_train)
        predicted = evaluator.predict(x_test)

        fitted = RandomForestClassifier(
            n_estimators=160,
            max_depth=6,
            min_samples_leaf=2,
            class_weight="balanced",
            random_state=42,
        )
        fitted.fit(features, labels)
        artifact = serialize_forest(fitted)
        portable_model = PortableRandomForest(artifact)

        metrics = {
            "balanced_accuracy": round(
                float(balanced_accuracy_score(y_test, predicted)), 4
            ),
            "f1_score": round(
                float(f1_score(y_test, predicted, zero_division=0)), 4
            ),
            "evaluation_records": len(y_test),
            "class_counts": {
                "not_solved": counts.get(0, 0),
                "solved": counts.get(1, 0),
            },
        }
        persisted = False
        persistence_note = ""
        if persist and db is not None and user_id is not None:
            if not _artifact_table_exists(db):
                persistence_note = (
                    " The model was fitted in memory, but the ai_personal_models "
                    "table is not present. Apply the pending AI model-artifact "
                    "migration before expecting saved models."
                )
            else:
                try:
                    stored = db.scalar(
                        select(AIPersonalModel).where(
                            AIPersonalModel.user_id == user_id
                        )
                    )
                    if stored is None:
                        stored = AIPersonalModel(
                            user_id=user_id,
                            algorithm="RandomForestClassifier",
                            artifact_version=1,
                            feature_schema_version=FEATURE_SCHEMA_VERSION,
                            training_fingerprint=fingerprint,
                            training_records=len(labels),
                            artifact=artifact,
                            metrics=metrics,
                        )
                        db.add(stored)
                    else:
                        stored.algorithm = "RandomForestClassifier"
                        stored.artifact_version = 1
                        stored.feature_schema_version = FEATURE_SCHEMA_VERSION
                        stored.training_fingerprint = fingerprint
                        stored.training_records = len(labels)
                        stored.artifact = artifact
                        stored.metrics = metrics
                        stored.trained_at = datetime.now(timezone.utc)
                    db.commit()
                    persisted = True
                except Exception as persist_error:
                    db.rollback()
                    persistence_note = (
                        " Model inference is available for this request, but "
                        f"database persistence failed ({type(persist_error).__name__})."
                    )

        result.update({
            "status": "trained_on_demand",
            "evaluation_records": len(y_test),
            "balanced_accuracy": metrics["balanced_accuracy"],
            "f1_score": metrics["f1_score"],
            "model_persisted": persisted,
            "model_version": 1,
            "training_fingerprint": fingerprint,
            "note": (
                "The model was trained from this user's APR attempts and eligible "
                "external per-problem outcomes, then stored as a versioned "
                "JSON tree artifact in the database."
                if persisted
                else "The model was fitted in memory. " + (
                    persistence_note or (
                        "Persistence was intentionally skipped for this read-only recommendation request."
                        if db is not None and user_id is not None
                        else "A database session was not supplied, so the artifact was not saved."
                    )
                )
            ),
            "_model": portable_model,
        })
        return result
    except Exception as exc:
        result["status"] = "training_unavailable"
        result["note"] = (
            f"Model training could not be completed: {type(exc).__name__}: {exc}"
        )
        return result



def _topic_analysis(db: Session, user_id: UUID) -> list[dict[str, Any]]:
    rows = db.execute(
        select(TopicMastery, Topic.name)
        .join(Topic, Topic.id == TopicMastery.topic_id)
        .where(
            TopicMastery.user_id == user_id,
            Topic.name != "Admin Permission Test",
        )
        .order_by(TopicMastery.mastery_score.asc(), Topic.name.asc())
    ).all()
    output = []
    for mastery, name in rows:
        output.append({
            "topic": name,
            "mastery_score": round(float(mastery.mastery_score or 0), 2),
            "problems_attempted": int(mastery.problems_attempted or 0),
            "problems_solved": int(mastery.problems_solved or 0),
            "accuracy_percentage": round(float(mastery.accuracy_percentage or 0), 2),
            "last_practiced_at": _utc(mastery.last_practiced_at),
        })
    return output


def analyze_user(
    db: Session, user_id: UUID, train: bool = False
) -> dict[str, Any]:
    platforms = _platform_overview(db, user_id)
    features, labels, attempt_details = _attempt_training_rows(db, user_id)
    topics = _topic_analysis(db, user_id)
    current_fingerprint = training_fingerprint(features, labels)
    saved_model = _get_saved_model(db, user_id)
    saved_model_is_current = bool(
        saved_model is not None
        and saved_model.artifact_version == 1
        and saved_model.feature_schema_version == FEATURE_SCHEMA_VERSION
        and saved_model.training_fingerprint == current_fingerprint
    )
    model_report = _train_model(features, labels, db, user_id) if train else {
        "status": "saved" if saved_model_is_current else "not_requested",
        "algorithm": "RandomForestClassifier",
        "training_records": len(labels),
        "model_persisted": saved_model_is_current,
        "model_version": saved_model.artifact_version if saved_model_is_current else None,
        **((saved_model.metrics or {}) if saved_model_is_current else {}),
        "note": (
            "A versioned model artifact matching the current training data is saved in the database."
            if saved_model_is_current
            else "Call POST /ai-agent/train to evaluate and persist a versioned artifact from APR attempts and eligible external per-problem outcomes."
        ),
    }

    apr_details = [
        item for item in attempt_details
        if item.get("source") == "apr_attempt"
    ]
    apr_labels = [
        int(item["is_solved"]) for item in apr_details
    ]
    difficulty_counts = Counter(
        (item.get("difficulty") or "Unknown").title()
        for item in apr_details
    )
    solved_count = sum(apr_labels)
    attempted_count = len(apr_labels)
    external_training_records = len(attempt_details) - attempted_count
    platform_coverage = {
        "connected_accounts": len(platforms),
        "synced_accounts": sum(1 for item in platforms if item["snapshot_at"]),
        "platforms_with_profile_data": sorted({
            item["platform"] for item in platforms if item["snapshot_at"]
        }),
    }
    weaknesses = [
        topic for topic in topics
        if topic["problems_attempted"] > 0
    ][:3]

    insights = []
    if attempted_count:
        accuracy = round((solved_count / attempted_count) * 100, 2)
        insights.append({
            "type": "practice_performance",
            "title": "APR recorded practice accuracy",
            "value": accuracy,
            "unit": "percent",
            "evidence": f"{solved_count} solved outcomes across {attempted_count} APR attempt records.",
        })
    else:
        accuracy = None
        insights.append({
            "type": "data_gap",
            "title": "No APR attempt history yet",
            "value": None,
            "evidence": "Platform profile aggregates cannot replace per-problem learning outcomes.",
        })

    if weaknesses:
        weakest = weaknesses[0]
        insights.append({
            "type": "topic_focus",
            "title": "Lowest recorded topic mastery",
            "value": weakest["topic"],
            "evidence": f"Recorded mastery is {weakest['mastery_score']}% from {weakest['problems_attempted']} attempted problems.",
        })

    limitations = [
        "External platform aggregate solved counts are not treated as per-problem labels.",
        "External per-problem outcomes are eligible for model training only when the linked platform account is ownership-verified.",
        "A missing problem from a platform response is not classified as unsolved.",
        "Cross-platform duplicate resolution is not inferred without a reliable problem identity match.",
    ]
    for platform in platforms:
        limitations.extend(platform["coverage_notes"])

    model_public = {key: value for key, value in model_report.items() if not key.startswith("_")}
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "data_scope": "authenticated_user_only",
        "platforms": platforms,
        "platform_coverage": platform_coverage,
        "practice_history": {
            "attempt_records": attempted_count,
            "solved_outcomes": solved_count,
            "not_solved_outcomes": attempted_count - solved_count,
            "accuracy_percentage": accuracy,
            "difficulty_distribution": dict(difficulty_counts),
        },
        "model_training_data": {
            "total_records": len(labels),
            "apr_attempt_records": attempted_count,
            "external_problem_records": external_training_records,
            "external_sources": sorted({
                item.get("source")
                for item in attempt_details
                if item.get("source") != "apr_attempt"
            }),
        },
        "topic_mastery": topics,
        "priority_topics": weaknesses,
        "insights": insights,
        "model": model_public,
        "data_limitations": list(dict.fromkeys(limitations)),
    }



def build_user_difficulty_model(
    db: Session, user_id: UUID
) -> dict[str, Any] | None:
    """Load a matching persisted model or train an in-memory fallback."""
    features, labels, details = _attempt_training_rows(db, user_id)
    fingerprint = training_fingerprint(features, labels)
    stored = _get_saved_model(db, user_id)

    model = None
    if (
        stored is not None
        and stored.artifact_version == 1
        and stored.feature_schema_version == FEATURE_SCHEMA_VERSION
        and stored.training_fingerprint == fingerprint
    ):
        try:
            model = PortableRandomForest(stored.artifact)
        except (KeyError, TypeError, ValueError):
            model = None

    if model is None:
        report = _train_model(features, labels, db, user_id, persist=False)
        model = report.get("_model")
        if report.get("status") != "trained_on_demand" or model is None:
            return None

    platform_counts = Counter(
        PLATFORM_VALUE.get(item.get("platform", ""), 0.0)
        for item in details
    )
    typical_platform = (
        platform_counts.most_common(1)[0][0] if platform_counts else 0.0
    )
    average_topic_count = (
        sum(len(item.get("topic_names", [])) for item in details) / len(details)
        if details else 1.0
    )
    average_attempts = (
        sum(float(value[3]) for value in features) / len(features)
        if features else 1.0
    )
    timed = [float(value[4]) for value in features if value[4] > 0]
    average_time = sum(timed) / len(timed) if timed else 0.0

    return {
        "model": model,
        "typical_platform": typical_platform,
        "average_topic_count": average_topic_count,
        "average_attempts": average_attempts,
        "average_time": average_time,
    }



def predict_topic_difficulty(
    model_bundle: dict[str, Any] | None,
    mastery_score: float,
) -> tuple[str, str] | None:
    """Choose a difficulty whose estimated success probability is near 68%."""
    if not model_bundle:
        return None

    model = model_bundle["model"]
    class_positions = {
        int(label): index for index, label in enumerate(model.classes_)
    }
    solved_position = class_positions.get(1)
    if solved_position is None:
        return None

    probabilities: list[tuple[float, str]] = []
    for difficulty, numeric in DIFFICULTY_VALUE.items():
        candidate = [[
            numeric,
            float(mastery_score),
            float(model_bundle["average_topic_count"]),
            float(model_bundle["average_attempts"]),
            float(model_bundle["average_time"]),
            float(model_bundle["typical_platform"]),
        ]]
        probability = float(model.predict_proba(candidate)[0][solved_position])
        probabilities.append((probability, difficulty.title()))

    probability, selected = min(
        probabilities,
        key=lambda item: abs(item[0] - 0.68),
    )
    return (
        selected,
        (
            f"Personal model estimates a {probability:.0%} success probability "
            f"for this difficulty based on your recorded practice and eligible platform outcomes."
        ),
    )


def recommend_difficulty_for_topic(
    db: Session,
    user_id: UUID,
    topic_name: str,
    mastery_score: float,
) -> tuple[str, str] | None:
    """Convenience wrapper for callers that need a single topic prediction."""
    del topic_name  # Topic-specific mastery is supplied by the caller.
    return predict_topic_difficulty(
        build_user_difficulty_model(db, user_id),
        mastery_score,
    )


def train_user_model(db: Session, user_id: UUID) -> dict[str, Any]:
    analysis = analyze_user(db, user_id, train=True)
    return {
        "message": (
            "The per-user model was fitted from APR attempts and eligible external per-problem outcomes."
            if analysis["model"]["status"] == "trained_on_demand"
            else "The model was not fitted; see the training status and data requirements."
        ),
        "training": analysis["model"],
        "data_summary": analysis["practice_history"],
        "platform_coverage": analysis["platform_coverage"],
        "data_limitations": analysis["data_limitations"],
    }
