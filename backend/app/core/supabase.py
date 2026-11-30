from supabase import Client, create_client

from app.core.config import settings


if not settings.supabase_url or not settings.supabase_publishable_key:
    raise RuntimeError(
        "Missing SUPABASE_URL or SUPABASE_PUBLISHABLE_KEY in backend/.env"
    )


supabase: Client = create_client(
    settings.supabase_url,
    settings.supabase_publishable_key,
)