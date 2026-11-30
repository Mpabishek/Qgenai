import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIRECTORY = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIRECTORY / '.env')


class Settings:
    """Application configuration loaded from environment variables."""

    app_name = os.getenv('APP_NAME', 'QGenAI API')
    app_version = os.getenv('APP_VERSION', '0.1.0')
    environment = os.getenv('ENVIRONMENT', 'development')

    supabase_url = os.getenv('SUPABASE_URL', '')
    supabase_publishable_key = os.getenv('SUPABASE_PUBLISHABLE_KEY', '')
    supabase_service_role_key = os.getenv('SUPABASE_SERVICE_ROLE_KEY', '')

    tutor_provider = os.getenv('TUTOR_PROVIDER', 'disabled').strip().lower()
    openai_api_key = os.getenv('OPENAI_API_KEY', '')
    openai_model = os.getenv('OPENAI_MODEL', '')
    gemini_api_key = os.getenv('GEMINI_API_KEY', '')
    gemini_model = os.getenv('GEMINI_MODEL', '')
    groq_api_key = os.getenv('GROQ_API_KEY', '')
    groq_model = os.getenv('GROQ_MODEL', 'qwen/qwen3.8-27b')
    mistral_api_key = os.getenv('MISTRAL_API_KEY', '')
    mistral_model = os.getenv('MISTRAL_MODEL', '')

    @property
    def cors_origins(self) -> list[str]:
        configured_origins = os.getenv(
            'BACKEND_CORS_ORIGINS',
            'http://localhost:5173,http://127.0.0.1:5173',
        )
        return [
            origin.strip()
            for origin in configured_origins.split(',')
            if origin.strip()
        ]


settings = Settings()
