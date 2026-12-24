from urllib.parse import quote

import httpx
from mcp.server.mcpserver.exceptions import ToolError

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
        """Send a GET request and return the `data` of the API's response.

        Failures become a ToolError, because the MCP server hides the text
        of any other exception from the AI.
        """
        async with httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
        ) as client:
            try:
                response = await client.get(path, params=params)
            except httpx.RequestError as exc:
                raise ToolError(
                    "The store is not reachable right now. Please try again later."
                ) from exc

        if not response.is_success:
            raise ToolError(self._error_message(response))
        return response.json()["data"]

    @staticmethod
    def _error_message(response: httpx.Response) -> str:
        """Return the API's own message, such as "Product not found"."""
        try:
            return response.json()["message"]
        except (ValueError, KeyError, TypeError):
            # Not our API's format, such as an error page from a proxy.
            return f"The store returned an error ({response.status_code})."


ecommerce_client = EcommerceClient()
