from recommender.ai_agent.model_artifact import (
    PortableRandomForest,
    training_fingerprint,
)


def _simple_artifact():
    return {
        "artifact_version": 1,
        "classes": [0, 1],
        "n_features": 1,
        "trees": [
            {
                "children_left": [1, -1, -1],
                "children_right": [2, -1, -1],
                "feature": [0, -2, -2],
                "threshold": [0.5, -2.0, -2.0],
                "value": [
                    [5.0, 5.0],
                    [9.0, 1.0],
                    [1.0, 9.0],
                ],
            }
        ],
    }


def test_portable_forest_predicts_probabilities_from_json_tree():
    model = PortableRandomForest(_simple_artifact())

    probabilities = model.predict_proba([[0.1], [0.9]])

    assert probabilities[0] == [0.9, 0.1]
    assert probabilities[1] == [0.1, 0.9]


def test_portable_forest_rejects_wrong_feature_count():
    model = PortableRandomForest(_simple_artifact())

    try:
        model.predict_proba([[0.1, 0.2]])
    except ValueError as error:
        assert "feature count" in str(error)
    else:
        raise AssertionError("Expected invalid feature count to be rejected")


def test_portable_forest_rejects_unknown_artifact_version():
    artifact = _simple_artifact()
    artifact["artifact_version"] = 999

    try:
        PortableRandomForest(artifact)
    except ValueError as error:
        assert "version" in str(error)
    else:
        raise AssertionError("Expected unknown artifact version to be rejected")


def test_training_fingerprint_is_stable_and_sensitive_to_labels():
    first = training_fingerprint([[1.0, 2.0]], [1])
    same = training_fingerprint([[1.0, 2.0]], [1])
    changed = training_fingerprint([[1.0, 2.0]], [0])

    assert first == same
    assert first != changed



def test_serialized_sklearn_forest_matches_portable_predictions():
    import pytest
    sklearn_ensemble = pytest.importorskip("sklearn.ensemble")
    from recommender.ai_agent.model_artifact import serialize_forest

    model = sklearn_ensemble.RandomForestClassifier(
        n_estimators=5,
        max_depth=3,
        random_state=7,
    )
    features = [[0.0], [0.2], [0.8], [1.0], [0.1], [0.9]]
    labels = [0, 0, 1, 1, 0, 1]
    model.fit(features, labels)

    portable = PortableRandomForest(serialize_forest(model))
    expected = model.predict_proba([[0.15], [0.85]])
    actual = portable.predict_proba([[0.15], [0.85]])

    for actual_row, expected_row in zip(actual, expected):
        assert actual_row == pytest.approx(expected_row.tolist())



def test_training_persists_versioned_json_artifact_per_user():
    from sqlalchemy import create_engine, select
    from sqlalchemy.orm import Session

    from recommender.database.base import Base
    from recommender.database.models import AIPersonalModel, User
    from recommender.ai_agent.service import _train_model

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = Session(engine)
    try:
        user = User(
            username="model-user",
            email="model-user@example.com",
            password_hash="test-only",
        )
        db.add(user)
        db.commit()

        labels = [0, 1] * 20
        features = [
            [
                float(index % 3 + 1),
                float((index * 7) % 100),
                float(index % 4),
                float(index % 5 + 1),
                float(index % 30),
                float(index % 4 + 1),
            ]
            for index in range(len(labels))
        ]

        report = _train_model(features, labels, db, user.id)

        assert report["status"] == "trained_on_demand"
        assert report["model_persisted"] is True
        stored = db.scalar(
            select(AIPersonalModel).where(AIPersonalModel.user_id == user.id)
        )
        assert stored is not None
        assert stored.artifact_version == 1
        assert stored.feature_schema_version == 1
        assert stored.training_records == 40
        assert stored.artifact["artifact_version"] == 1
        restored = PortableRandomForest(stored.artifact)
        assert len(restored.predict_proba([features[0]])) == 1
    finally:
        db.close()
        engine.dispose()
