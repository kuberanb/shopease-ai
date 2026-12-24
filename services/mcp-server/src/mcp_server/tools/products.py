from typing import Annotated

from mcp.server.mcpserver import MCPServer
from pydantic import Field

from mcp_server.clients.ecommerce import ecommerce_client


def register_product_tools(mcp: MCPServer) -> None:

    @mcp.tool()
    async def search_products(
        query: Annotated[str, Field(max_length=100)],
        limit: int = 5,
    ) -> dict:
        """Search the store's product catalog by keyword.

        Use this when customers want to find products
        in the store. Each result has a slug, which
        get_product_details needs.
        """
        limit = max(1, min(limit, 20))

        return await ecommerce_client.search_products(
            query=query,
            limit=limit,
        )

    @mcp.tool()
    async def get_product_details(
        slug: str,
    ) -> dict:
        """Retrieve detailed information about a product
        using its slug, as returned by search_products.
        """
        return await ecommerce_client.get_product(
            slug=slug,
        )
