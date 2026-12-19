import asyncio
from collections.abc import Mapping
from functools import lru_cache

from supabase import Client, create_client

from app.core.config import Settings, get_settings


@lru_cache(maxsize=1)
def get_storage_client() -> Client:
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_role_key:
        raise RuntimeError(
            "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required for Storage"
        )
    return create_client(
        settings.supabase_url,
        settings.supabase_service_role_key.get_secret_value(),
    )


class StorageService:
    def __init__(
        self,
        settings: Settings | None = None,
        client: Client | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._client = client or get_storage_client()

    async def upload_bytes(
        self,
        *,
        path: str,
        content: bytes,
        content_type: str,
    ) -> str:
        await asyncio.to_thread(
            self._client.storage.from_(self._settings.supabase_storage_bucket).upload,
            path,
            content,
            {"content-type": content_type, "upsert": "false"},
        )
        return path

    async def create_signed_url(
        self,
        *,
        path: str,
        expires_in_seconds: int = 3600,
    ) -> str:
        response: Mapping[str, object] = await asyncio.to_thread(
            self._client.storage.from_(self._settings.supabase_storage_bucket)
            .create_signed_url,
            path,
            expires_in_seconds,
        )
        signed_url = response.get("signedURL") or response.get("signedUrl")
        if not isinstance(signed_url, str) or not signed_url:
            raise RuntimeError("Supabase did not return a signed Storage URL")
        return signed_url
