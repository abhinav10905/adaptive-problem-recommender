from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Adaptive Problem Recommender"
    DEBUG: bool = False

    DATABASE_URL: str

    # Authentication settings
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Google Identity Services
    GOOGLE_CLIENT_ID: str | None = None

    # CodeNudge Groq AI settings
    # Keep GEMINI_API_KEY because the existing .env uses this name.
    # The value stored here must be your Groq API key.
    GEMINI_API_KEY: str | None = None

    # Groq configuration
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    GROQ_TEMPERATURE: float = 0.2
    GROQ_TIMEOUT_SECONDS: int = 60

    # Maximum generated tokens for different tasks
    GROQ_HINT_MAX_COMPLETION_TOKENS: int = 1600
    GROQ_DEBUG_MAX_COMPLETION_TOKENS: int = 4096
    GROQ_GENERATE_MAX_COMPLETION_TOKENS: int = 4096

    # Retained for compatibility with existing configuration.
    # Groq requests use GROQ_MODEL instead.
    GEMINI_MODEL: str = "gemini-3.8-flash"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
