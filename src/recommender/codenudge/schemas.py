
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


ProgrammingLanguage = Literal[
    "Python",
    "C",
    "C++",
    "Java",
    "JavaScript",
]


class ProblemInput(BaseModel):
    problem_url: HttpUrl


class HintRequest(ProblemInput):
    hint_level: int = Field(default=1, ge=1, le=3)


class CodeHelpRequest(ProblemInput):
    language: ProgrammingLanguage
    code: str = Field(min_length=1, max_length=20000)
    error_message: str | None = Field(default=None, max_length=5000)
    expected_output: str | None = Field(default=None, max_length=3000)
    actual_output: str | None = Field(default=None, max_length=3000)


class GenerateCodeRequest(ProblemInput):
    language: ProgrammingLanguage


class AIResponse(BaseModel):
    response: str


class ProblemDetailsResponse(BaseModel):
    platform: str
    problem_identifier: str
    title: str
    problem_statement: str
    problem_url: str


class VideoSearchResponse(BaseModel):
    platform: str
    problem_identifier: str
    search_query: str
    youtube_search_url: str
