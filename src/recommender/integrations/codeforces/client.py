
import threading
import time
from typing import Any

import requests


CODEFORCES_API_URL = "https://codeforces.com/api"

CODEFORCES_PROBLEMSET_URL = (
    "https://codeforces.com/api/problemset.problems"
)

REQUEST_TIMEOUT = 30
REQUEST_INTERVAL_SECONDS = 2.1

SUBMISSION_BATCH_SIZE = 1000
MAX_SUBMISSIONS_TO_SCAN = 10000

HEADERS = {
    "User-Agent": "AdaptiveProblemRecommender/1.0",
}


class CodeforcesAPIError(Exception):
    """Raised when a Codeforces API request fails."""


class CodeforcesUserNotFoundError(CodeforcesAPIError):
    """Raised when a Codeforces handle does not exist."""


_rate_limit_lock = threading.Lock()
_last_request_time = 0.0


def _wait_for_rate_limit() -> None:
    """
    Enforce a process-local delay between Codeforces API requests.

    This protects requests made by this Python process. If the application
    is deployed with multiple workers or instances, a shared rate limiter
    would be needed to coordinate all of them.
    """
    global _last_request_time

    with _rate_limit_lock:
        now = time.monotonic()
        elapsed = now - _last_request_time

        if elapsed < REQUEST_INTERVAL_SECONDS:
            time.sleep(REQUEST_INTERVAL_SECONDS - elapsed)

        _last_request_time = time.monotonic()


def _request_api(
    method: str,
    params: dict[str, Any] | None = None,
) -> Any:
    _wait_for_rate_limit()

    url = f"{CODEFORCES_API_URL}/{method}"

    try:
        response = requests.get(
            url,
            params=params,
            timeout=REQUEST_TIMEOUT,
            headers=HEADERS,
        )
        response.raise_for_status()
        payload = response.json()

    except requests.RequestException as exc:
        raise CodeforcesAPIError(
            f"Unable to connect to Codeforces: {exc}"
        ) from exc

    except ValueError as exc:
        raise CodeforcesAPIError(
            "Codeforces returned an invalid JSON response."
        ) from exc

    if not isinstance(payload, dict):
        raise CodeforcesAPIError(
            "Codeforces returned an unexpected response."
        )

    if payload.get("status") != "OK":
        comment = payload.get(
            "comment",
            "Codeforces API request failed.",
        )

        raise CodeforcesAPIError(str(comment))

    return payload.get("result")


# ---------------------------------------------------------------------
# Existing problem catalogue functionality
# ---------------------------------------------------------------------

def fetch_problems() -> list[dict]:
    """Fetch public Codeforces problems and their statistics."""
    try:
        response = requests.get(
            CODEFORCES_PROBLEMSET_URL,
            timeout=REQUEST_TIMEOUT,
            headers=HEADERS,
        )
        response.raise_for_status()
        result = response.json()

    except requests.RequestException as exc:
        raise CodeforcesAPIError(
            f"Unable to connect to Codeforces: {exc}"
        ) from exc

    except ValueError as exc:
        raise CodeforcesAPIError(
            "Codeforces returned an invalid JSON response."
        ) from exc

    if result.get("status") != "OK":
        raise CodeforcesAPIError(
            result.get(
                "comment",
                "Codeforces API request failed.",
            )
        )

    data = result.get("result") or {}
    problems = data.get("problems") or []

    return problems


# ---------------------------------------------------------------------
# User profile functionality
# ---------------------------------------------------------------------

def fetch_user_info(handle: str) -> dict:
    """Fetch a public Codeforces user profile."""
    try:
        result = _request_api(
            "user.info",
            {"handles": handle},
        )

    except CodeforcesAPIError as exc:
        message = str(exc).lower()

        if "not found" in message or "handle" in message:
            raise CodeforcesUserNotFoundError(
                f"Codeforces handle '{handle}' was not found."
            ) from exc

        raise

    if not isinstance(result, list) or not result:
        raise CodeforcesUserNotFoundError(
            f"Codeforces handle '{handle}' was not found."
        )

    return result[0]


def fetch_user_submissions(
    handle: str,
    start: int = 1,
    count: int = SUBMISSION_BATCH_SIZE,
) -> list[dict]:
    """
    Fetch one page of a user's submissions.

    Codeforces uses a 1-based start position.
    """
    if start < 1:
        raise ValueError("Submission start position must be at least 1.")

    if count < 1:
        raise ValueError("Submission count must be positive.")

    result = _request_api(
        "user.status",
        {
            "handle": handle,
            "from": start,
            "count": count,
        },
    )

    if not isinstance(result, list):
        raise CodeforcesAPIError(
            "Codeforces returned an invalid submission list."
        )

    return result


def fetch_all_user_submissions(
    handle: str,
    batch_size: int = SUBMISSION_BATCH_SIZE,
    max_submissions: int = MAX_SUBMISSIONS_TO_SCAN,
) -> dict:
    """
    Fetch submissions in batches, up to a fixed scan limit.

    The result explicitly indicates whether the entire available history
    was scanned. A capped scan must not be interpreted as an all-time total.
    """
    if batch_size < 1 or max_submissions < 1:
        raise ValueError("Submission scan limits must be positive.")

    submissions: list[dict] = []
    history_complete = False

    start = 1

    while len(submissions) < max_submissions:
        remaining = max_submissions - len(submissions)
        current_batch_size = min(batch_size, remaining)

        batch = fetch_user_submissions(
            handle=handle,
            start=start,
            count=current_batch_size,
        )

        submissions.extend(batch)

        if len(batch) < current_batch_size:
            history_complete = True
            break

        start += len(batch)

    return {
        "submissions": submissions,
        "submissions_scanned": len(submissions),
        "history_complete": history_complete,
        "scan_limit": max_submissions,
    }


def fetch_user_rating_history(handle: str) -> list[dict]:
    """Fetch a user's public Codeforces contest rating history."""
    result = _request_api(
        "user.rating",
        {"handle": handle},
    )

    if not isinstance(result, list):
        raise CodeforcesAPIError(
            "Codeforces returned an invalid rating history."
        )

    return result
