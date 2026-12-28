
from typing import Annotated

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from mcp_server.clients.ecommerce import ecommerce_client
from mcp_server.core.periods import Period

def get_customer_token(ctx: Context) -> str:
    """Extract the authenticated customer's Bearer token."""

    headers = ctx.headers or {}
    authorization = headers.get("authorization", "").strip()

    if not authorization:
        raise ToolError("Customer authentication is required.")

    scheme, separator, token = authorization.partition(" ")

    if not separator or scheme.lower() != "bearer" or not token.strip():
        raise ToolError("Invalid customer authentication.")

    return token.strip()


def register_order_tools(mcp: MCPServer) -> None:

    @mcp.tool()
    async def get_my_orders(
        ctx: Context,
        page: Annotated[int, Field(ge=1)] = 1,
        page_size: Annotated[int, Field(ge=1, le=50)] = 10,
    ) -> dict:
        """Retrieve the authenticated customer's orders, newest first.

        Use this to find the customer's latest orders or order history.
        """
        token = get_customer_token(ctx)

        return await ecommerce_client.list_orders(
            token=token,
            page=page,
            page_size=page_size,
        )

    @mcp.tool()
    async def get_order_details(
        ctx: Context,
        order_number: Annotated[
            str, Field(min_length=1, max_length=50)
        ] | None = None,
    ) -> dict:
        """Retrieve an order and its products.

        Provide an order number when the customer mentions one.
        If omitted, retrieve the customer's latest order.
        """
        token = get_customer_token(ctx)

        return await ecommerce_client.get_order(
            token=token,
            order_number=order_number,
        )
    
    
    @mcp.tool()
    async def get_my_spending(
        ctx: Context,
        period: Period = "this_month",
    ) -> dict:
        """Calculate the authenticated customer's spending.

        Supported periods:
        - today
        - this_week
        - this_month
        - last_month
        - this_year
        - all_time

        Returns order count, total ordered amount, paid amount,
        and the applicable date range.
        """
        token = get_customer_token(ctx)

        return await ecommerce_client.get_spending(
            token=token,
            period=period,
        )


    @mcp.tool()
    async def find_orders_with_product(
        ctx: Context,
        product_name: Annotated[str, Field(min_length=1, max_length=100)],
    ) -> dict:
        """Find the customer's orders containing a particular product.

        Useful when the customer refers to an order by its product name.
        """
        token = get_customer_token(ctx)

        return await ecommerce_client.find_orders_with_product(
            token=token,
            product_name=product_name,
        )

    @mcp.tool()
    async def cancel_my_order(
        ctx: Context,
        order_number: Annotated[str, Field(min_length=1, max_length=50)],
    ) -> dict:
        """Cancel an order belonging to the authenticated customer.

        Call this when the customer asks to cancel an order. The application
        then asks the customer to approve it, before anything is cancelled.
        """
        token = get_customer_token(ctx)

        return await ecommerce_client.cancel_order(
            token=token,
            order_number=order_number,
        )

