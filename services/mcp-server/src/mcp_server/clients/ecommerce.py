from urllib.parse import quote

import httpx

from mcp_server.config import settings

API_PREFIX = "/api/v1"


class EcommerceClient:
    def __init__(self):
        self.base_url = settings.ecommerce_api_url.rstrip("/") + API_PREFIX
        self.timeout = settings.request_timeout

    async def search_products(
        self,
        query: str,
        limit: int = 5,
    ) -> dict:
        """Return one page of products: items, page, page_size and total."""
        return await self._get(
            "/products",
            params={
                "search": query,
                "page_size": limit,
            },
        )

    async def get_product(
        self,
        slug: str,
    ) -> dict:
        return await self._get(f"/products/{quote(slug, safe='')}")

    async def _get(
        self,
        path: str,
        params: dict | None = None,
    ) -> dict:
        """Send a GET request and return the `data` of the API's response."""
        async with httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
        ) as client:
            response = await client.get(path, params=params)

            response.raise_for_status()
            return response.json()["data"]


ecommerce_client = EcommerceClient()
