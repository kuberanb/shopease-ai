
from langchain_mcp_adapters.client import MultiServerMCPClient

from ai_service.core.config import get_settings


async def load_tools(token:str):
    """Load MCP tools using the authenticated customers token"""
    
    settings = get_settings()

    client = MultiServerMCPClient({
        "ecommerce":{
                "transport": "streamable_http",
                "url": settings.mcp_server_url,
                "headers": {
                    "Authorization": f"Bearer {token}",
                },
        }

    },)

    return await client.get_tools()