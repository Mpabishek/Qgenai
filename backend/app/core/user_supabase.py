from supabase import Client, create_client

from app.core.config import settings


def get_user_supabase(access_token: str) -> Client:
    """
    Create a Supabase client that uses the
    authenticated user's access token for
    PostgREST requests.

    This allows Supabase RLS policies using
    auth.uid() to identify the current user.
    """

    if (
        not settings.supabase_url
        or not settings.supabase_publishable_key
    ):
        raise RuntimeError(
            "Missing SUPABASE_URL or "
            "SUPABASE_PUBLISHABLE_KEY in backend/.env"
        )

    user_supabase: Client = create_client(
        settings.supabase_url,
        settings.supabase_publishable_key,
    )

    user_supabase.postgrest.auth(
        access_token
    )

    return user_supabase