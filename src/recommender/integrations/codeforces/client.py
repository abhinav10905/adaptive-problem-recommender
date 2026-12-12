
import requests


CODEFORCES_API_URL = (
    "https://codeforces.com/api/problemset.problems"
)


class CodeforcesAPIError(Exception):
    """Raised when the Codeforces API request fails."""


def fetch_problems() -> list[dict]:
    """
    Fetch public Codeforces problems and their statistics.

    Each returned problem includes its problem metadata and,
    when available, its rating.
    """

    try:
        response = requests.get(
            CODEFORCES_API_URL,
            timeout=30,
            headers={
                "User-Agent": "AdaptiveProblemRecommender/1.0"
            },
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
