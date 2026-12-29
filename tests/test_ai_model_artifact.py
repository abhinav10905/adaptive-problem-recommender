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
