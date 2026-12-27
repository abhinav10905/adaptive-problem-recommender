
import json
import re
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlparse, parse_qs

import requests


PROFILE_URL = "https://www.codechef.com/users/{handle}"
REQUEST_TIMEOUT = 20

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml",
}


class CodeChefAPIError(Exception):
    """Raised when CodeChef profile data cannot be retrieved."""


class CodeChefUserNotFoundError(CodeChefAPIError):
    """Raised when a CodeChef profile does not exist."""


class CodeChefProfileParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)

        self.rating_sections: list[dict[str, Any]] = []
        self.current_rating_section: dict[str, Any] | None = None
        self.rating_depth = 0
        self.current_rating_number = False

        self.total_solved: int | None = None
        self.global_rank: int | None = None
        self.country_rank: int | None = None

        self._capture_h3 = False
        self._h3_text: list[str] = []

        self._rank_capture: str | None = None
        self._rank_text: list[str] = []

    @staticmethod
    def _extract_number(text: str) -> int | None:
        match = re.search(r"[\d,]+", text)
        if not match:
            return None
        return int(match.group(0).replace(",", ""))

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        classes = set(attributes.get("class", "").split())

        if tag == "div" and "rating-header" in classes:
            self.current_rating_section = {
                "text": [],
                "rating": None,
            }
            self.rating_depth = 1
            return

        if self.current_rating_section is not None:
            if tag == "div":
                self.rating_depth += 1

            if "rating-number" in classes:
                self.current_rating_number = True

        if tag == "h3":
            self._capture_h3 = True
            self._h3_text = []

        if tag == "a":
            href = attributes.get("href", "")
            parsed = urlparse(href)
            query = parse_qs(parsed.query)

            # Global ranking link: /ratings/all
            if (
                parsed.path.rstrip("/") == "/ratings/all"
                and not query.get("filterBy")
            ):
                self._rank_capture = "global"
                self._rank_text = []

            # Country ranking link:
            # /ratings/all?filterBy=Country%3DIndia
            elif parsed.path.rstrip("/") == "/ratings/all":
                filters = query.get("filterBy", [])

                if any(
                    value.lower() == "country=india"
                    for value in filters
                ):
                    self._rank_capture = "country"
                    self._rank_text = []

    def handle_endtag(self, tag):
        if self.current_rating_section is not None:
            if self.current_rating_number and tag == "div":
                self.current_rating_number = False

            if tag == "div":
                self.rating_depth -= 1

                if self.rating_depth <= 0:
                    self.rating_sections.append(
                        self.current_rating_section
                    )
                    self.current_rating_section = None

        if self._capture_h3 and tag == "h3":
            text = " ".join(self._h3_text)

            match = re.search(
                r"Total\s+Problems\s+Solved\s*:\s*([\d,]+)",
                text,
                re.IGNORECASE,
            )

            if match:
                self.total_solved = int(
                    match.group(1).replace(",", "")
                )

            self._capture_h3 = False

        if self._rank_capture and tag == "a":
            rank = self._extract_number(
                " ".join(self._rank_text)
            )

            if self._rank_capture == "global":
                self.global_rank = rank
            elif self._rank_capture == "country":
                self.country_rank = rank

            self._rank_capture = None
            self._rank_text = []

    def handle_data(self, data):
        cleaned = data.strip()

        if not cleaned:
            return

        if self.current_rating_section is not None:
            self.current_rating_section["text"].append(cleaned)

            if self.current_rating_number:
                rating = self._extract_number(cleaned)

                if rating is not None:
                    self.current_rating_section["rating"] = rating

        if self._capture_h3:
            self._h3_text.append(cleaned)

        if self._rank_capture:
            self._rank_text.append(cleaned)


def _extract_json_object(source: str, start: int) -> dict:
    opening = source.find("{", start)

    if opening == -1:
        raise CodeChefAPIError(
            "CodeChef contest-history data was not found."
        )

    depth = 0
    in_string = False
    escaped = False

    for index in range(opening, len(source)):
        char = source[index]

        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue

        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1

            if depth == 0:
                raw = source[opening:index + 1]

                try:
                    return json.loads(raw)
                except json.JSONDecodeError as error:
                    raise CodeChefAPIError(
                        "CodeChef contest-history data is invalid."
                    ) from error

    raise CodeChefAPIError(
        "CodeChef contest-history data is incomplete."
    )


def _extract_contest_history(html: str) -> dict[str, list[dict]]:
    key = '"date_versus_rating"'
    key_position = html.find(key)

    if key_position == -1:
        return {
            "all": [],
            "all_old": [],
            "dsa_monday": [],
        }

    colon_position = html.find(":", key_position + len(key))

    if colon_position == -1:
        raise CodeChefAPIError(
            "CodeChef contest-history data is malformed."
        )

    data = _extract_json_object(html, colon_position + 1)

    if not isinstance(data, dict):
        raise CodeChefAPIError(
            "CodeChef contest-history data has an unexpected format."
        )

    normalized = {}

    for category in ("all", "all_old", "dsa_monday"):
        entries = data.get(category, [])

        if not isinstance(entries, list):
            entries = []

        normalized[category] = [
            entry for entry in entries
            if isinstance(entry, dict)
        ]

    return normalized


def _extract_highest_rating(
    section_text: list[str],
) -> int | None:
    text = " ".join(section_text)

    match = re.search(
        r"Highest\s+Rating\s*([\d,]+)",
        text,
        re.IGNORECASE,
    )

    if not match:
        return None

    return int(match.group(1).replace(",", ""))


def _normalize_contest(entry: dict) -> dict:
    def number(value):
        if value is None:
            return None

        try:
            return int(str(value).replace(",", ""))
        except (ValueError, TypeError):
            return None

    return {
        "code": entry.get("code"),
        "name": entry.get("name"),
        "date": entry.get("end_date"),
        "year": entry.get("getyear"),
        "month": entry.get("getmonth"),
        "day": entry.get("getday"),
        "rating": number(entry.get("rating")),
        "rank": number(entry.get("rank")),
        "reason": entry.get("reason"),
        "penalised_in": entry.get("penalised_in"),
    }


def fetch_codechef_profile(handle: str) -> dict[str, Any]:
    handle = handle.strip()

    if not handle:
        raise ValueError("CodeChef username cannot be empty.")

    url = PROFILE_URL.format(handle=handle)

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=REQUEST_TIMEOUT,
        )
    except requests.RequestException as error:
        raise CodeChefAPIError(
            "Unable to connect to CodeChef."
        ) from error

    if response.status_code == 404:
        raise CodeChefUserNotFoundError(
            f"CodeChef profile '{handle}' was not found."
        )

    if response.status_code != 200:
        raise CodeChefAPIError(
            f"CodeChef returned HTTP {response.status_code}."
        )

    html = response.text

    if not html:
        raise CodeChefAPIError(
            "CodeChef returned an empty profile page."
        )

    if (
        "Page not found" in html
        or "User not found" in html
    ):
        raise CodeChefUserNotFoundError(
            f"CodeChef profile '{handle}' was not found."
        )

    parser = CodeChefProfileParser()

    try:
        parser.feed(html)
        parser.close()
    except Exception as error:
        raise CodeChefAPIError(
            "Unable to parse the CodeChef profile."
        ) from error

    if not parser.rating_sections:
        raise CodeChefAPIError(
            "Could not identify the CodeChef rating section. "
            "The profile page structure may have changed."
        )

    overall_section = parser.rating_sections[0]
    current_rating = overall_section["rating"]

    if current_rating is None:
        raise CodeChefAPIError(
            "Could not read the overall CodeChef rating."
        )

    max_rating = _extract_highest_rating(
        overall_section["text"]
    )

    dsa_section = (
        parser.rating_sections[1]
        if len(parser.rating_sections) > 1
        else None
    )

    dsa_rating = (
        dsa_section["rating"]
        if dsa_section
        else None
    )

    dsa_highest_rating = (
        _extract_highest_rating(dsa_section["text"])
        if dsa_section
        else None
    )

    if parser.total_solved is None:
        raise CodeChefAPIError(
            "Could not read the total problems solved."
        )

    contest_history = _extract_contest_history(html)

    overall_contests = [
        _normalize_contest(item)
        for item in contest_history["all"]
    ]

    old_contests = [
        _normalize_contest(item)
        for item in contest_history["all_old"]
    ]

    dsa_contests = [
        _normalize_contest(item)
        for item in contest_history["dsa_monday"]
    ]

    return {
        "handle": handle,
        "profile_url": url,
        "total_solved": parser.total_solved,
        "current_rating": current_rating,
        "max_rating": max_rating,
        "global_rank": parser.global_rank,
        "country_rank": parser.country_rank,
        "dsa_rating": dsa_rating,
        "dsa_max_rating": dsa_highest_rating,
        "contest_history": {
            "all": overall_contests,
            "all_old": old_contests,
            "dsa_monday": dsa_contests,
        },
        "contest_count": (
            len(overall_contests) + len(old_contests)
        ),
        "dsa_contest_count": len(dsa_contests),
    }
