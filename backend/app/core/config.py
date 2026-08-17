import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIRECTORY = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIRECTORY / '.env')


class Settings:
    """Read non-secret local configuration from environment variables."""

    app_name = os.getenv('APP_NAME', 'QGenAI API')
    app_version = os.getenv('APP_VERSION', '0.1.0')
    environment = os.getenv('ENVIRONMENT', 'development')

    @property
    def cors_origins(self) -> list[str]:
        configured_origins = os.getenv(
            'BACKEND_CORS_ORIGINS',
            'http://localhost:5173,http://127.0.0.1:5173',
        )
        return [origin.strip() for origin in configured_origins.split(',') if origin.strip()]


settings = Settings()
