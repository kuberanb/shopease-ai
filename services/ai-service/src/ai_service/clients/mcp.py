
from langchain_mcp_adapters.client import MultiServerMCPClient

from ai_service.config import settings


mcp_client = MultiServerMCPClient(
    {
        "ecommerce": {
            "transport": "streamable_http",
            "url": settings.mcp_server_url,
        }
    }
)


async def load_tools():
    return await mcp_client.get_tools()