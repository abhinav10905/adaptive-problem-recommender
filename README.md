# Adaptive Problem Recommender

An intelligent platform designed to personalize coding practice through adaptive problem recommendations, performance analysis, and structured learning paths.

## Overview

The Adaptive Problem Recommender aims to help programmers improve their problem-solving skills by recommending coding problems based on their experience, performance, topic mastery, and learning goals.

The project is being developed as a backend-first application using FastAPI and PostgreSQL.

## Current Development Status

### Implemented

- User registration and authentication
- Secure password hashing using Argon2
- JWT-based authentication
- User profile management
- User preference management
- PostgreSQL database integration
- SQLAlchemy ORM models
- Alembic database migrations
- FastAPI interactive API documentation

### Planned Features

- Multi-platform coding profiles
- LeetCode, Codeforces, CodeChef, and HackerRank integrations
- Personalized coding problem recommendations
- Dynamic difficulty adjustment
- Topic-wise mastery tracking
- Daily coding problem planner
- Revision recommendations
- Progress prediction
- Personalized learning paths
- Performance comparison with anonymized users of similar experience levels

*Planned features are not yet implemented.*

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Authentication | JWT |
| Password Security | Argon2 |
| API Documentation | Swagger UI |
| Version Control | Git and GitHub |

## Project Structure

```text
adaptive-problem-recommender/
│
├── alembic/
│   └── versions/
│
├── dashboard/
│
├── docs/
│
├── scripts/
│   └── init_db.py
│
├── src/
│   └── recommender/
│       ├── algorithms/
│       ├── analytics/
│       ├── cohorts/
│       ├── core/
│       ├── database/
│       ├── integrations/
│       │   ├── codeforces/
│       │   └── leetcode/
│       ├── learning_paths/
│       ├── ml/
│       ├── planner/
│       ├── platforms/
│       ├── prediction/
│       ├── recommendations/
│       ├── revision/
│       ├── users/
│       └── main.py
│
├── tests/
│
├── .env.example
├── .gitignore
├── alembic.ini
├── requirements.txt
├── test_db.py
└── README.md
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/abhinav10905/adaptive-problem-recommender.git
cd adaptive-problem-recommender
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
py -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create your local `.env` file using the example:

```powershell
Copy-Item .env.example .env
```

Update `.env` with your own PostgreSQL database connection details and a secure JWT secret.

Never commit your `.env` file or expose your credentials.

### 5. Set up PostgreSQL

Install and start PostgreSQL, then create a database for the application.

Configure the database connection in `.env` according to the settings expected by the application.

### 6. Run database migrations

```powershell
python -m alembic upgrade head
```

### 7. Start the application

```powershell
python -m uvicorn recommender.main:app --reload --app-dir src
```

The API will be available at:

http://127.0.0.1:8000

## API Documentation

Once the application is running, access the interactive Swagger documentation:

http://127.0.0.1:8000/docs

### Current API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | API home |
| GET | `/health` | Health check |
| POST | `/auth/register` | Register a user |
| POST | `/auth/login` | Authenticate a user |
| GET | `/auth/me` | Get authenticated user |
| GET | `/users/me` | Get user profile |
| PATCH | `/users/me` | Update user profile |
| GET | `/users/me/preferences` | Get user preferences |
| PUT | `/users/me/preferences` | Update user preferences |

Authentication-protected endpoints require a valid bearer token.

## Development Roadmap

The project is being developed incrementally.

1. Backend and database foundation
2. Authentication and user management
3. Multi-platform coding profile management
4. Coding problem collection and integrations
5. Personalized recommendation engine
6. Dynamic difficulty adjustment
7. Topic mastery and analytics
8. Daily planning and revision system
9. Progress prediction and learning paths
10. Testing, deployment, and optimization

## Contributing

Contributions, suggestions, and feedback are welcome.

If you would like to contribute:

1. Fork the repository.
2. Create a feature branch.
3. Make your changes.
4. Test your implementation.
5. Submit a pull request.

## License

A license has not yet been selected for this project.

## Project Status

**Currently under active development.**

This repository represents an evolving project. Features and architecture may change as development progresses.
