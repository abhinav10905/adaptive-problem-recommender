
import requests


LEETCODE_GRAPHQL_URL = "https://leetcode.com/graphql"

PROFILE_STATS_QUERY = """
query getUserProfile($username: String!) {
    allQuestionsCount {
        difficulty
        count
    }
    matchedUser(username: $username) {
        username
        profile {
            ranking
        }
        submitStatsGlobal {
            acSubmissionNum {
                difficulty
                count
            }
        }
    }
    userContestRanking(username: $username) {
        rating
        globalRanking
    }
}
"""


class LeetCodeAPIError(Exception):
    """Raised when the LeetCode API request fails."""


class LeetCodeUserNotFoundError(LeetCodeAPIError):
    """Raised when the requested LeetCode user does not exist."""


def fetch_public_stats(username: str) -> dict:
    """
    Fetch public LeetCode statistics for a username.

    No LeetCode login credentials or session cookies are required.
    """

    username = username.strip()

    if not username:
        raise ValueError("LeetCode username cannot be empty.")

    headers = {
        "Content-Type": "application/json",
        "Referer": f"https://leetcode.com/{username}/",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/130.0.0.0 Safari/537.36"
        ),
    }

    payload = {
        "query": PROFILE_STATS_QUERY,
        "variables": {
            "username": username,
        },
    }

    try:
        response = requests.post(
            LEETCODE_GRAPHQL_URL,
            json=payload,
            headers=headers,
            timeout=20,
        )
        response.raise_for_status()

        result = response.json()

    except requests.RequestException as exc:
        raise LeetCodeAPIError(
            f"Unable to connect to LeetCode: {exc}"
        ) from exc

    except ValueError as exc:
        raise LeetCodeAPIError(
            "LeetCode returned an invalid JSON response."
        ) from exc

    if result.get("errors"):
        error_message = result["errors"][0].get(
            "message",
            "Unknown GraphQL error.",
        )

        if not result.get("data", {}).get("matchedUser"):
            raise LeetCodeUserNotFoundError(
                f"LeetCode user '{username}' was not found."
            )

        raise LeetCodeAPIError(
            f"LeetCode GraphQL error: {error_message}"
        )

    data = result.get("data") or {}
    user_data = data.get("matchedUser")

    if user_data is None:
        raise LeetCodeUserNotFoundError(
            f"LeetCode user '{username}' was not found."
        )

    submit_stats = (
        user_data.get("submitStatsGlobal") or {}
    )

    accepted_submissions = (
        submit_stats.get("acSubmissionNum") or []
    )

    solved_counts = {
        "Easy": 0,
        "Medium": 0,
        "Hard": 0,
    }

    for item in accepted_submissions:
        difficulty = item.get("difficulty")

        if difficulty in solved_counts:
            solved_counts[difficulty] = int(
                item.get("count", 0)
            )

    total_solved = sum(solved_counts.values())

    all_questions = data.get("allQuestionsCount") or []

    question_counts = {
        item.get("difficulty"): int(item.get("count", 0))
        for item in all_questions
    }

    total_questions = sum(
        question_counts.get(level, 0)
        for level in ("Easy", "Medium", "Hard")
    )

    profile = user_data.get("profile") or {}
    contest = data.get("userContestRanking")

    contest_rating = None

    if contest and contest.get("rating") is not None:
        contest_rating = float(contest["rating"])

    global_ranking = profile.get("ranking")

    return {
        "total_solved": total_solved,
        "easy_solved": solved_counts["Easy"],
        "medium_solved": solved_counts["Medium"],
        "hard_solved": solved_counts["Hard"],
        "total_questions": total_questions or None,
        "global_ranking": (
            int(global_ranking)
            if global_ranking is not None
            else None
        ),
        "contest_rating": contest_rating,
    }
