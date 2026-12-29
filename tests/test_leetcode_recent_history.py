from recommender.integrations.leetcode import client


def test_recent_accepted_submissions_are_normalized(monkeypatch):
    monkeypatch.setattr(
        client,
        "execute_graphql",
        lambda query, variables: {
            "recentAcSubmissionList": [
                {
                    "id": 123,
                    "title": "Two Sum",
                    "titleSlug": "two-sum",
                    "timestamp": "1700000000",
                },
                {
                    "id": 124,
                    "title": "Add Two Numbers",
                    "titleSlug": "add-two-numbers",
                    "timestamp": "invalid",
                },
            ]
        },
    )

    result = client.fetch_recent_accepted_submissions("example", limit=20)

    assert result[0] == {
        "submission_id": "123",
        "title": "Two Sum",
        "title_slug": "two-sum",
        "timestamp": 1700000000,
        "status": "solved",
    }
    assert result[1]["timestamp"] is None
    assert all(item["status"] == "solved" for item in result)


def test_recent_accepted_submissions_enforces_public_limit():
    try:
        client.fetch_recent_accepted_submissions("example", limit=21)
    except ValueError as error:
        assert "1..20" in str(error)
    else:
        raise AssertionError("Expected the public recent-history cap to apply")


def test_recent_accepted_submissions_rejects_missing_user(monkeypatch):
    monkeypatch.setattr(
        client,
        "execute_graphql",
        lambda query, variables: {"recentAcSubmissionList": None},
    )

    try:
        client.fetch_recent_accepted_submissions("missing-user")
    except client.LeetCodeUserNotFoundError:
        pass
    else:
        raise AssertionError("Expected missing LeetCode user to be rejected")
