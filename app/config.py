import os

class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "Smart Content Moderator & Sentiment Analyzer")
    API_KEY: str | None = os.getenv("API_KEY")  # optional. If set, requests must send `x-api-key` header
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    HF_CACHE_DIR: str | None = os.getenv("HF_CACHE_DIR")
    SENTIMENT_MODEL: str = os.getenv("SENTIMENT_MODEL", "ProsusAI/finbert")
    MODERATION_MODEL: str = os.getenv("MODERATION_MODEL", "unitary/unbiased-toxic-roberta")
    NER_MODEL: str = os.getenv("NER_MODEL", "dslim/bert-base-NER")
    THREAT_LABELS: tuple[str, ...] = tuple(l.strip() for l in os.getenv(
        "THREAT_LABELS",
        "threat,identity_attack,insult,obscene,toxic,severe_toxic,sexual_explicit"
    ).split(","))
    MODERATION_THRESHOLD: float = float(os.getenv("MODERATION_THRESHOLD", "0.5"))
    ENABLE_REDIS: bool = os.getenv("ENABLE_REDIS", "false").lower() in {"1","true","yes","y"}
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    CACHE_TTL_SECONDS: int = int(os.getenv("CACHE_TTL_SECONDS", "600"))
    MAX_TEXT_LENGTH: int = int(os.getenv("MAX_TEXT_LENGTH", "5000"))
    REQUEST_TIMEOUT_SECONDS: int = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "30"))
    # CORS
    CORS_ORIGINS: tuple[str, ...] = tuple(o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(","))
    # Azure Monitor / App Insights
    APPLICATIONINSIGHTS_CONNECTION_STRING: str | None = os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING")


# --- JWT & Rate Limiting ---
    JWT_SECRET: str | None = os.getenv('JWT_SECRET')
    JWT_ALGORITHM: str = os.getenv('JWT_ALGORITHM', 'HS256')
    JWT_ISSUER: str | None = os.getenv('JWT_ISSUER')
    JWT_AUDIENCE: str | None = os.getenv('JWT_AUDIENCE')
    RATE_LIMIT: str = os.getenv('RATE_LIMIT', '100/minute')

# --- Finance model swap (FinBERT) ---
    SENTIMENT_MODEL: str = os.getenv('SENTIMENT_MODEL', 'ProsusAI/finbert')
    # Keep moderation & NER as before; they can be overridden via env vars.

settings = Settings()
