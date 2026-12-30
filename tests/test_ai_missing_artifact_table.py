from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from recommender.ai_agent.service import analyze_user, build_user_difficulty_model
from recommender.database.base import Base
from recommender.database.models import AIPersonalModel, User


def test_ai_analysis_and_recommendation_fallback_when_artifact_table_is_missing():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    AIPersonalModel.__table__.drop(engine)

    with Session(engine) as db:
        user = User(
            username="no-artifact-table",
            email="no-artifact-table@example.com",
            password_hash="test-only",
        )
        db.add(user)
        db.commit()

        analysis = analyze_user(db, user.id)

        assert analysis["data_scope"] == "authenticated_user_only"
        assert analysis["model"]["status"] == "not_requested"
        assert analysis["model"]["model_persisted"] is False
        assert "ai_personal_models" in analysis["model"]["note"]
        assert build_user_difficulty_model(db, user.id) is None

    engine.dispose()
