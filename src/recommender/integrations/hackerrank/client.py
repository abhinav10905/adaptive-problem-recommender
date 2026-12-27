
from typing import Any
from urllib.parse import quote

import requests


BASE_URL = "https://www.hackerrank.com/rest"
REQUEST_TIMEOUT = 20

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
}


class HackerRankAPIError(Exception):
    """Raised when HackerRank profile data cannot be retrieved."""


class HackerRankUserNotFoundError(HackerRankAPIError):
    """Raised when a HackerRank profile does not exist."""


def _request_json(
    session: requests.Session,
    endpoint: str,
    *,
    required: bool = False,
) -> Any:
    url = f"{BASE_URL}/{endpoint.lstrip('/')}"

    try:
        response = session.get(
            url,
            headers=HEADERS,
            timeout=REQUEST_TIMEOUT,
        )

        if response.status_code == 404:
            if required:
                raise HackerRankUserNotFoundError(
                    "The HackerRank profile or required endpoint "
                    "was not found."
                )
            return None

        response.raise_for_status()

        try:
            return response.json()
        except ValueError as error:
            if required:
                raise HackerRankAPIError(
                    "HackerRank returned invalid JSON."
                ) from error
            return None

    except HackerRankUserNotFoundError:
        raise

    except requests.RequestException as error:
        if required:
            raise HackerRankAPIError(
                "Unable to retrieve required HackerRank profile data."
            ) from error

        return None


def _extract_models(data: Any) -> list[dict[str, Any]]:
    if isinstance(data, list):
        return [
            item for item in data
            if isinstance(item, dict)
        ]

    if isinstance(data, dict):
        models = data.get("models", [])

        if isinstance(models, list):
            return [
                item for item in models
                if isinstance(item, dict)
            ]

    return []


def _normalize_track_scores(
    data: Any,
) -> list[dict[str, Any]]:
    tracks = []

    if not isinstance(data, list):
        return tracks

    for item in data:
        if not isinstance(item, dict):
            continue

        practice = item.get("practice")
        contest = item.get("contest")

        if not isinstance(practice, dict):
            practice = {}

        if not isinstance(contest, dict):
            contest = {}

        medals = contest.get("medals")

        if not isinstance(medals, dict):
            medals = {}

        tracks.append({
            "track_id": item.get("track_id"),
            "name": item.get("name"),
            "slug": item.get("slug"),
            "practice": {
                "score": practice.get("score"),
                "rank": practice.get("rank"),
                "leaderboard_location": (
                    practice.get("location_on_leaderboard")
                    if isinstance(
                        practice.get("location_on_leaderboard"),
                        list,
                    )
                    else []
                ),
            },
            "contest": {
                "score": contest.get("score"),
                "rank": contest.get("rank"),
                "level": contest.get("level"),
                "medals": {
                    "gold": medals.get("gold", 0),
                    "silver": medals.get("silver", 0),
                    "bronze": medals.get("bronze", 0),
                },
            },
        })

    return tracks


def fetch_hackerrank_profile(handle: str) -> dict[str, Any]:
    handle = handle.strip()

    if not handle:
        raise ValueError("HackerRank username cannot be empty.")

    encoded_handle = quote(handle, safe="")

    profile_endpoint = (
        f"contests/master/hackers/{encoded_handle}/profile"
    )

    scores_endpoint = (
        f"hackers/{encoded_handle}/scores_elo"
    )

    try:
        with requests.Session() as session:
            profile_response = _request_json(
                session,
                profile_endpoint,
                required=True,
            )

            if not isinstance(profile_response, dict):
                raise HackerRankAPIError(
                    "HackerRank returned an unexpected profile format."
                )

            profile = profile_response.get("model")

            if not isinstance(profile, dict):
                raise HackerRankUserNotFoundError(
                    f"HackerRank profile '{handle}' was not found."
                )

            if profile.get("deleted") is True:
                raise HackerRankUserNotFoundError(
                    f"HackerRank profile '{handle}' is deleted."
                )

            returned_username = profile.get("username")

            if (
                not returned_username
                or returned_username.lower() != handle.lower()
            ):
                raise HackerRankUserNotFoundError(
                    f"HackerRank profile '{handle}' could not be verified."
                )

            scores_response = _request_json(
                session,
                scores_endpoint,
                required=True,
            )

            if not isinstance(scores_response, list):
                raise HackerRankAPIError(
                    "HackerRank returned an unexpected track-score format."
                )

            badges_response = _request_json(
                session,
                f"hackers/{encoded_handle}/badges",
            )

            contests_response = _request_json(
                session,
                (
                    f"hackers/{encoded_handle}/"
                    "contest_participation?offset=0&limit=100"
                ),
            )

            rating_history_response = _request_json(
                session,
                f"hackers/{encoded_handle}/rating_histories_elo",
            )

            submissions_response = _request_json(
                session,
                f"hackers/{encoded_handle}/submission_histories",
            )

            challenges_response = _request_json(
                session,
                (
                    f"hackers/{encoded_handle}/recent_challenges"
                    "?limit=100&response_version=v2"
                ),
            )

    except HackerRankAPIError:
        raise

    except Exception as error:
        raise HackerRankAPIError(
            "Unable to fetch HackerRank profile information."
        ) from error

    badges = _extract_models(badges_response)
    contests = _extract_models(contests_response)
    rating_history = _extract_models(rating_history_response)
    recent_challenges = _extract_models(challenges_response)

    if isinstance(submissions_response, dict):
        submission_history = submissions_response
    else:
        submission_history = {}

    contest_total = (
        contests_response.get("total")
        if isinstance(contests_response, dict)
        else None
    )

    if not isinstance(contest_total, int):
        contest_total = len(contests)

    profile_url = (
        f"https://www.hackerrank.com/{encoded_handle}"
    )

    return {
        "handle": returned_username,
        "profile_url": profile_url,
        "hacker_id": profile.get("id"),
        "country": profile.get("country"),
        "created_at": profile.get("created_at"),
        "level": profile.get("level"),
        "title": profile.get("title"),
        "languages": (
            profile.get("languages")
            if isinstance(profile.get("languages"), list)
            else []
        ),
        "website": profile.get("website"),
        "short_bio": profile.get("short_bio"),
        "total_solved": None,
        "current_rating": None,
        "max_rating": None,
        "contest_count": contest_total,
        "track_scores": _normalize_track_scores(
            scores_response
        ),
        "badges": badges,
        "contest_participation": contests,
        "rating_history": rating_history,
        "submission_history": submission_history,
        "recent_challenges": recent_challenges,
    }
