import os
import warnings
from pydantic_settings import BaseSettings

INSECURE_DEFAULT_SECRET_KEY = "change-this-to-a-random-secret-key-in-production"


class Settings(BaseSettings):
    PROJECT_NAME: str = "Predictive Analytics & Demand Forecasting Platform"
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/demand_forecast_db"

    SECRET_KEY: str = INSECURE_DEFAULT_SECRET_KEY
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Comma-separated list of frontend origins allowed to call this API.
    ALLOWED_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    UPLOAD_DIR: str = "uploads"
    MODEL_DIR: str = "models"

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # e.g. POSTGRES_PASSWORD, which docker-compose reads directly

    @property
    def allowed_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]


settings = Settings()

# Ensure required directories exist
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.MODEL_DIR, exist_ok=True)

# Refuse to silently run with the placeholder secret key -- every token would be
# signed with a value anyone can find in this repo's history, letting an attacker
# forge valid JWTs. Loud warning here; enforced as a hard error at app startup
# (see app/main.py) so it's impossible to miss.
if settings.SECRET_KEY == INSECURE_DEFAULT_SECRET_KEY:
    warnings.warn(
        "SECRET_KEY is still the insecure default. Set a random SECRET_KEY in your .env "
        "file before running this outside of local development.",
        stacklevel=2,
    )
