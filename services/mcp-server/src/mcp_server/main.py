from mcp.server.mcpserver import MCPServer

from mcp_server.tools.products import register_product_tools
from mcp_server.tools.orders import register_order_tools

mcp = MCPServer(name="Ecommerce MCP Server")

register_product_tools(mcp=mcp)
register_order_tools(mcp=mcp)


def main() -> None:
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8002,
    )


if __name__ == "__main__":
    main()
