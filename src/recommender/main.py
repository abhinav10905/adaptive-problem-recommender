
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from recommender.users.routes import router as auth_router
from recommender.users.profile_routes import router as profile_router
from recommender.users.platform_routes import router as platform_router

from recommender.integrations.leetcode.routes import (
    router as leetcode_router,
)

from recommender.integrations.codeforces.routes import (
    router as codeforces_router,
)

from recommender.integrations.codechef.routes import (
    router as codechef_router,
)

from recommender.integrations.hackerrank.routes import (
    router as hackerrank_router,
)

from recommender.topic_mastery.routes import (
    router as topic_mastery_router,
)

from recommender.recommendations.routes import (
    router as recommendations_router,
)

from recommender.planner.routes import router as planner_router
from recommender.prediction.routes import router as prediction_router

from recommender.learning_paths.routes import (
    router as learning_paths_router,
)

from recommender.analytics.routes import router as analytics_router

from recommender.codenudge.routes import (
    router as codenudge_router,
)

from recommender.ai_agent.routes import router as ai_agent_router


app = FastAPI(
    title="Adaptive Problem Recommender",
    description=(
        "An intelligent platform for personalized coding "
        "problem recommendations."
    ),
    version="1.0.0",
)


origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://adaptive-problem-recommender-ogip.vercel.app",
    "https://adaptive-problem-recommender-iota.vercel.app",
]


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=(
        r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"
        r"|^https://adaptive-problem-recommender.*\.vercel\.app$"
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth_router)
app.include_router(profile_router)
app.include_router(platform_router)

app.include_router(leetcode_router)
app.include_router(codeforces_router)
app.include_router(codechef_router)
app.include_router(hackerrank_router)

app.include_router(topic_mastery_router)
app.include_router(recommendations_router)
app.include_router(planner_router)
app.include_router(prediction_router)
app.include_router(learning_paths_router)
app.include_router(analytics_router)

# CodeNudge
app.include_router(codenudge_router)
app.include_router(ai_agent_router)


@app.get("/")
def home():
    return {
        "message": "Adaptive Problem Recommender API is running!",
        "status": "success",
        "version": "1.0.0",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Adaptive Problem Recommender",
    }
