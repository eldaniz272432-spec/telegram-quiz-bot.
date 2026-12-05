"""HTTP client для Backend API (без бизнес-логики на стороне бота)."""

import httpx

from bot.config import get_bot_settings


async def fetch_api_health() -> dict:
    settings = get_bot_settings()
    url = f"{settings.backend_api_url.rstrip('/')}/health"
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.json()