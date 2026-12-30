import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from urllib.parse import quote

import httpx
from mcp.server.mcpserver.exceptions import ToolError

from mcp_server.core.config import settings
from mcp_server.core.periods import Period, period_range, to_store_time

API_PREFIX = "/api/v1"

# Must match CUSTOMER_CAN_CANCEL in ecommerce-service, which has the last word.
CAN_CANCEL = ("pending", "confirmed")

# find_orders_with_product needs one request per order, so it stops here.
MAX_SEARCHED_ORDERS = 20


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
        return await self._request(
            "GET",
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
        return await self._request("GET", f"/products/{quote(slug, safe='')}")

    async def list_orders(
        self,
        token: str,
        page: int = 1,
        page_size: int = 10,
    ) -> dict:
        """Return one page of the customer's orders, newest first."""
        orders = await self._request(
            "GET",
            "/orders",
            token=token,
            params={
                "page": page,
                "page_size": page_size,
            },
        )

        for order in orders["items"]:
            order["created_at"] = to_store_time(order["created_at"]).isoformat()

        return orders

    async def get_order(
        self,
        token: str,
        order_number: str | None = None,
    ) -> dict:
        """Return one order with its products. Without a number: the latest one."""
        if order_number is None:
            orders = await self.list_orders(token, page_size=1)
            if not orders["items"]:
                raise ToolError("This customer has no orders yet.")
            order_id = orders["items"][0]["id"]
        else:
            order_id = await self._find_order_id(token, order_number)

        return await self._get_order_by_id(token, order_id)

    async def cancel_order(
        self,
        token: str,
        order_number: str,
    ) -> dict:
        order_id = await self._find_order_id(token, order_number)
        return await self._request("POST", f"/orders/{order_id}/cancel", token=token)

    async def find_orders_with_product(
        self,
        token: str,
        product_name: str,
    ) -> dict:
        """Return the newest orders that contain a product, with only that product."""
        page = await self.list_orders(token, page_size=MAX_SEARCHED_ORDERS)
        slots = asyncio.Semaphore(5)

        async def load(order_id: str) -> dict:
            async with slots:
                return await self._get_order_by_id(token, order_id)

        orders = await asyncio.gather(*(load(order["id"]) for order in page["items"]))

        # Without the plural "s", so "headphones" also finds "Wireless Headphone".
        words = [word.rstrip("s") for word in product_name.lower().split()]
        found = []

        for order in orders:
            items = [
                item
                for item in order["items"]
                if all(word in item["product_name"].lower() for word in words)
            ]
            if items:
                found.append({**order, "items": items})

        return {
            "orders": found,
            "searched_orders": len(orders),
            "total_orders": page["total"],
        }

    async def get_spending(
        self,
        token: str,
        period: Period,
    ) -> dict:
        """Add up the orders that were placed in a period, without cancelled ones."""
        start, end = period_range(period, datetime.now(UTC))
        count = 0
        ordered = paid = Decimal("0.00")
        currency = None

        async for order in self._iter_orders(token):
            created_at = datetime.fromisoformat(order["created_at"])
            if created_at < start:
                break  # newest first, so every other order is older too
            if created_at >= end or order["status"] == "cancelled":
                continue

            count += 1
            currency = order["currency"]
            ordered += Decimal(order["total"])
            if order["payment_status"] == "paid":
                paid += Decimal(order["total"])

        return {
            "period": period,
            "from": None if period == "all_time" else str(start.date()),
            "to": str(end.date() - timedelta(days=1)),
            "order_count": count,
            "ordered_total": str(ordered),
            "paid_total": str(paid),
            "currency": currency,
        }

    async def _get_order_by_id(self, token: str, order_id: str) -> dict:
        order = await self._request("GET", f"/orders/{order_id}", token=token)

        for entry in (order, *order["history"]):
            entry["created_at"] = to_store_time(entry["created_at"]).isoformat()

        order["can_cancel"] = order["status"] in CAN_CANCEL
        return order

    async def _find_order_id(self, token: str, order_number: str) -> str:
        """The API needs the order's id, but customers only know its number."""
        wanted = order_number.strip().upper()

        async for order in self._iter_orders(token):
            if order["order_number"] == wanted:
                return order["id"]

        raise ToolError(f"No order {wanted} in this customer's account.")

    async def _iter_orders(self, token: str) -> AsyncIterator[dict]:
        """Yield every order of the customer, newest first, page by page."""
        page = 1

        while True:
            orders = await self.list_orders(token, page=page, page_size=100)

            for order in orders["items"]:
                yield order

            if page * orders["page_size"] >= orders["total"]:
                return
            page += 1

    async def _request(
        self,
        method: str,
        path: str,
        *,
        token: str | None = None,
        params: dict | None = None,
    ) -> dict:
        """Send a request and return the `data` of the API's response.

        Failures become a ToolError, because the MCP server hides the text
        of any other exception from the AI.
        """
        headers = {"Authorization": f"Bearer {token}"} if token else None

        async with httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
        ) as client:
            try:
                response = await client.request(
                    method, path, params=params, headers=headers
                )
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
