"""Safe JSON serialization and inference for per-user random-forest models.

The database stores tree arrays as JSON, never Python pickle payloads. This
keeps artifacts portable across ephemeral application instances and avoids
unpickling executable objects.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any


ARTIFACT_VERSION = 1
FEATURE_SCHEMA_VERSION = 1


def training_fingerprint(
    features: list[list[float]],
    labels: list[int],
) -> str:
    payload = json.dumps(
        {"features": features, "labels": labels},
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def serialize_forest(model: Any) -> dict[str, Any]:
    """Convert a fitted sklearn RandomForestClassifier to plain JSON values."""
    trees = []
    for estimator in model.estimators_:
        tree = estimator.tree_
        trees.append({
            "children_left": tree.children_left.tolist(),
            "children_right": tree.children_right.tolist(),
            "feature": tree.feature.tolist(),
            "threshold": tree.threshold.tolist(),
            "value": tree.value[:, 0, :].tolist(),
        })

    return {
        "artifact_version": ARTIFACT_VERSION,
        "classes": [int(value) for value in model.classes_.tolist()],
        "n_features": int(model.n_features_in_),
        "trees": trees,
    }


class PortableRandomForest:
    """Small inference-only forest implementation backed by JSON tree arrays."""

    def __init__(self, artifact: dict[str, Any]):
        if artifact.get("artifact_version") != ARTIFACT_VERSION:
            raise ValueError("Unsupported AI model artifact version.")

        self.classes_ = [int(value) for value in artifact["classes"]]
        self.n_features_in_ = int(artifact["n_features"])
        self.trees = artifact["trees"]

        if not self.classes_ or not self.trees:
            raise ValueError("The saved AI model artifact is empty.")

        for tree in self.trees:
            lengths = {
                len(tree["children_left"]),
                len(tree["children_right"]),
                len(tree["feature"]),
                len(tree["threshold"]),
                len(tree["value"]),
            }
            if len(lengths) != 1 or not lengths or next(iter(lengths)) == 0:
                raise ValueError("The saved AI model contains an invalid tree.")

    def _tree_probabilities(
        self,
        tree: dict[str, Any],
        sample: list[float],
    ) -> list[float]:
        node = 0
        left = tree["children_left"]
        right = tree["children_right"]

        while left[node] != right[node]:
            feature_index = int(tree["feature"][node])
            if feature_index < 0 or feature_index >= len(sample):
                raise ValueError("The saved AI model expects different features.")
            if float(sample[feature_index]) <= float(tree["threshold"][node]):
                node = int(left[node])
            else:
                node = int(right[node])

        counts = [max(0.0, float(value)) for value in tree["value"][node]]
        total = sum(counts)
        if total <= 0:
            return [1.0 / len(self.classes_)] * len(self.classes_)
        return [value / total for value in counts]

    def predict_proba(self, samples: list[list[float]]) -> list[list[float]]:
        results = []
        for sample in samples:
            if len(sample) != self.n_features_in_:
                raise ValueError("The saved AI model expects a different feature count.")
            probabilities = [0.0] * len(self.classes_)
            for tree in self.trees:
                tree_probabilities = self._tree_probabilities(tree, sample)
                for index, value in enumerate(tree_probabilities):
                    probabilities[index] += value
            results.append([
                value / len(self.trees) for value in probabilities
            ])
        return results


def portable_model_from_sklearn(model: Any) -> PortableRandomForest:
    return PortableRandomForest(serialize_forest(model))
