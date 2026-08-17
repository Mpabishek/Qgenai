from fastapi import APIRouter

from app.core.config import settings

router = APIRouter(tags=['health'])


@router.get('/health')
async def get_health() -> dict[str, str]:
    """Return a small response that proves the API is running."""
    return {
        'status': 'ok',
        'service': settings.app_name,
        'version': settings.app_version,
    }
