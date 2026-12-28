# ShopEase MCP server

Gives the AI service its tools for the store. It has no LLM and no database: every tool calls ecommerce-service.

| Tool | What it does |
|---|---|
| `search_products`, `get_product_details` | The public catalog |
| `get_my_orders`, `get_order_details` | The customer's orders. Without a number, the latest one |
| `find_orders_with_product` | Orders that contain a product, among the newest 20 |
| `get_my_spending` | What the customer spent today, this week, this month, last month, this year or in total, in Indian time |
| `cancel_my_order` | Cancels a pending or confirmed order |

The order tools need the header `Authorization: Bearer <access token>` of the customer. ecommerce-service checks it, so a customer only reaches their own orders. The token is never a tool argument, so the LLM can't see or choose it.

## Run and check

Start ecommerce-service (port 8000) first. `.env` holds `ECOMMERCE_API_URL` and `REQUEST_TIMEOUT`.

```
uv run mcp-server
uv run ruff check .
```

The server listens on http://127.0.0.1:8002/mcp.
