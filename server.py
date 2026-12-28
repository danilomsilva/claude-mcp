"""The rooms MCP server: lets Claude use the booking system in fake_api.py."""

from datetime import date
from typing import Annotated

import httpx2
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

API_URL = "http://127.0.0.1:9000"

mcp = MCPServer("rooms")


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True))
async def find_available_rooms(
    day: date,
    hour: Annotated[int, Field(ge=0, le=23)],
    people: Annotated[int, Field(ge=1)],
) -> list[dict]:
    """Find meeting rooms that are free at a given day and hour and fit the group."""
    async with httpx2.AsyncClient(base_url=API_URL) as api:
        response = await api.get(
            "/rooms/available",
            params={"day": day.isoformat(), "hour": hour, "people": people},
        )
        response.raise_for_status()
        return response.json()


if __name__ == "__main__":
    # Uses stdio: Claude starts this file and talks to it through stdin/stdout,
    # so never print() here. It would corrupt the messages.
    mcp.run()
