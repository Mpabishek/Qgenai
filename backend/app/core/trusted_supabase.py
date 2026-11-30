"""Backend-only Supabase client for trusted question metadata reads."""

from supabase import Client, create_client

from app.core.config import settings


def get_trusted_supabase() -> Client:
    """Create a privileged client only when a trusted read is requested.

    Callers must first authorize the related user-owned records with the
    user's token. This client must never be used to read practice attempts.
    """

    if not settings.supabase_url or not settings.supabase_service_role_key:
        raise RuntimeError(
            "Missing SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY in backend configuration"
        )

    return create_client(
        settings.supabase_url,
        settings.supabase_service_role_key,
    )
