import requests

LEETCODE_GRAPHQL_URL = "https://leetcode.com/graphql"

PROFILE_STATS_QUERY = """
query getUserProfile($username: String!) {
    allQuestionsCount { difficulty count }
    matchedUser(username: $username) {
        username
        profile { ranking }
        submitStatsGlobal {
            acSubmissionNum { difficulty count }
        }
    }
    userContestRanking(username: $username) { rating globalRanking }
}
"""

PROFILE_ABOUT_ME_QUERY = """
query getUserProfile($username: String!) {
    matchedUser(username: $username) {
        username
        profile { aboutMe }
    }
}
"""

RECENT_ACCEPTED_QUERY = """
query recentAcSubmissions($username: String!, $limit: Int!) {
    recentAcSubmissionList(username: $username, limit: $limit) {
        id
        title
        titleSlug
        timestamp
    }
}
"""


PROBLEMSET_QUERY = """
query problemsetQuestionList(
    $categorySlug: String, $limit: Int, $skip: Int,
    $filters: QuestionListFilterInput
) {
    problemsetQuestionList: questionList(
        categorySlug: $categorySlug limit: $limit
        skip: $skip filters: $filters
    ) {
        total: totalNum
        questions: data {
            frontendQuestionId: questionFrontendId
            title titleSlug difficulty paidOnly: isPaidOnly
            topicTags { name id slug }
        }
    }
}
"""


class LeetCodeAPIError(Exception):
    """Raised when the LeetCode API request fails."""


class LeetCodeUserNotFoundError(LeetCodeAPIError):
    """Raised when the requested LeetCode user does not exist."""


def get_headers() -> dict:
    return {
        "Content-Type": "application/json",
        "Referer": "https://leetcode.com/",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/130.0.0.0 Safari/537.36"
        ),
    }


def execute_graphql(query: str, variables: dict) -> dict:
    try:
        response = requests.post(
            LEETCODE_GRAPHQL_URL,
            json={"query": query, "variables": variables},
            headers=get_headers(),
            timeout=30,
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
        message = result["errors"][0].get(
            "message", "Unknown GraphQL error."
        )
        raise LeetCodeAPIError(f"LeetCode GraphQL error: {message}")
    if not result.get("data"):
        raise LeetCodeAPIError(
            "LeetCode returned an empty GraphQL response."
        )
    return result["data"]


def fetch_profile_about_me(username: str) -> str:
    username = username.strip()
    if not username:
        raise ValueError("LeetCode username cannot be empty.")
    data = execute_graphql(
        PROFILE_ABOUT_ME_QUERY, {"username": username}
    )
    matched = data.get("matchedUser")
    if matched is None:
        raise LeetCodeUserNotFoundError(
            f"LeetCode user '{username}' was not found."
        )
    return str((matched.get("profile") or {}).get("aboutMe") or "")


def fetch_public_stats(username: str) -> dict:
    username = username.strip()
    if not username:
        raise ValueError("LeetCode username cannot be empty.")
    data = execute_graphql(
        PROFILE_STATS_QUERY, {"username": username}
    )
    user_data = data.get("matchedUser")
    if user_data is None:
        raise LeetCodeUserNotFoundError(
            f"LeetCode user '{username}' was not found."
        )
    submit_stats = user_data.get("submitStatsGlobal") or {}
    accepted = submit_stats.get("acSubmissionNum") or []
    solved = {"Easy": 0, "Medium": 0, "Hard": 0}
    for item in accepted:
        difficulty = item.get("difficulty")
        if difficulty in solved:
            solved[difficulty] = int(item.get("count", 0))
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
    rating = (
        float(contest["rating"])
        if contest and contest.get("rating") is not None
        else None
    )
    ranking = profile.get("ranking")
    return {
        "total_solved": sum(solved.values()),
        "easy_solved": solved["Easy"],
        "medium_solved": solved["Medium"],
        "hard_solved": solved["Hard"],
        "total_questions": total_questions or None,
        "global_ranking": int(ranking) if ranking is not None else None,
        "contest_rating": rating,
    }


def fetch_problems(page_size: int = 100) -> list[dict]:
    if not 1 <= page_size <= 100:
        raise ValueError("Page size must be between 1 and 100.")
    problems = []
    skip = 0
    total = None
    while total is None or skip < total:
        data = execute_graphql(
            PROBLEMSET_QUERY,
            {
                "categorySlug": "",
                "skip": skip,
                "limit": page_size,
                "filters": {},
            },
        )
        problemset = data.get("problemsetQuestionList")
        if not problemset:
            raise LeetCodeAPIError(
                "LeetCode did not return the problem list."
            )
        if total is None:
            total = int(problemset.get("total", 0))
        batch = problemset.get("questions") or []
        if not batch:
            break
        problems.extend(batch)
        skip += len(batch)
    return problems



def fetch_recent_accepted_submissions(
    username: str,
    limit: int = 20,
) -> list[dict]:
    """Fetch the public, limited recent accepted-submission window.

    LeetCode's public query does not expose a complete account history here;
    this function intentionally caps the request at 20 and returns only
    accepted submissions supplied by the recentAcSubmissionList endpoint.
    """
    username = username.strip()
    if not username:
        raise ValueError("LeetCode username cannot be empty.")
    if not 1 <= limit <= 20:
        raise ValueError("Recent accepted submission limit must be 1..20.")

    data = execute_graphql(
        RECENT_ACCEPTED_QUERY,
        {"username": username, "limit": limit},
    )
    submissions = data.get("recentAcSubmissionList")
    if submissions is None:
        raise LeetCodeUserNotFoundError(
            f"LeetCode user '{username}' was not found."
        )
    if not isinstance(submissions, list):
        raise LeetCodeAPIError(
            "LeetCode returned an invalid recent accepted-submission list."
        )

    normalized = []
    for item in submissions:
        if not isinstance(item, dict):
            continue
        slug = item.get("titleSlug")
        title = item.get("title")
        timestamp = item.get("timestamp")
        if not isinstance(slug, str) or not slug or not isinstance(title, str):
            continue
        try:
            timestamp_value = int(timestamp)
        except (TypeError, ValueError):
            timestamp_value = None
        normalized.append({
            "submission_id": str(item.get("id")) if item.get("id") is not None else None,
            "title": title,
            "title_slug": slug,
            "timestamp": timestamp_value,
            "status": "solved",
        })
    return normalized
