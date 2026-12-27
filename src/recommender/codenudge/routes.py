
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from recommender.codenudge.ai_service import GeminiServiceError
from recommender.codenudge.schemas import (
    AIResponse,
    CodeHelpRequest,
    GenerateCodeRequest,
    HintRequest,
    ProblemDetailsResponse,
    ProblemInput,
    VideoSearchResponse,
)
from recommender.codenudge.service import (
    ProblemRetrievalError,
    debug_code,
    generate_solution,
    get_hint,
    get_problem_details,
    get_video_search,
)
from recommender.database.models import User
from recommender.users.routes import get_current_user


router = APIRouter(
    prefix="/codenudge",
    tags=["CodeNudge"],
)


CurrentUser = Annotated[
    User,
    Depends(get_current_user),
]


def handle_ai_error(error: GeminiServiceError):
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=str(error),
    )


def handle_retrieval_error(error: ProblemRetrievalError):
    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail=str(error),
    )


@router.get("/platforms")
def get_supported_platforms(
    current_user: CurrentUser,
):
    return {
        "platforms": [
            {"id": "leetcode", "name": "LeetCode"},
            {"id": "codeforces", "name": "Codeforces"},
            {"id": "codechef", "name": "CodeChef"},
            {"id": "hackerrank", "name": "HackerRank"},
        ]
    }


@router.post(
    "/problem",
    response_model=ProblemDetailsResponse,
)
def retrieve_problem(
    request: ProblemInput,
    current_user: CurrentUser,
):
    try:
        result = get_problem_details(str(request.problem_url))
        return ProblemDetailsResponse(**result)

    except ProblemRetrievalError as error:
        handle_retrieval_error(error)


@router.post(
    "/hint",
    response_model=AIResponse,
)
def create_hint(
    request: HintRequest,
    current_user: CurrentUser,
):
    try:
        result = get_hint(
            problem_url=str(request.problem_url),
            hint_level=request.hint_level,
        )
        return AIResponse(response=result)

    except ProblemRetrievalError as error:
        handle_retrieval_error(error)

    except GeminiServiceError as error:
        handle_ai_error(error)


@router.post(
    "/videos",
    response_model=VideoSearchResponse,
)
def find_videos(
    request: ProblemInput,
    current_user: CurrentUser,
):
    try:
        result = get_video_search(
            problem_url=str(request.problem_url),
        )
        return VideoSearchResponse(**result)

    except ProblemRetrievalError as error:
        handle_retrieval_error(error)


@router.post(
    "/debug",
    response_model=AIResponse,
)
def debug_solution(
    request: CodeHelpRequest,
    current_user: CurrentUser,
):
    try:
        result = debug_code(
            problem_url=str(request.problem_url),
            language=request.language,
            code=request.code,
            error_message=request.error_message,
            expected_output=request.expected_output,
            actual_output=request.actual_output,
        )
        return AIResponse(response=result)

    except ProblemRetrievalError as error:
        handle_retrieval_error(error)

    except GeminiServiceError as error:
        handle_ai_error(error)


@router.post(
    "/generate",
    response_model=AIResponse,
)
def generate_code(
    request: GenerateCodeRequest,
    current_user: CurrentUser,
):
    try:
        result = generate_solution(
            problem_url=str(request.problem_url),
            language=request.language,
        )
        return AIResponse(response=result)

    except ProblemRetrievalError as error:
        handle_retrieval_error(error)

    except GeminiServiceError as error:
        handle_ai_error(error)
