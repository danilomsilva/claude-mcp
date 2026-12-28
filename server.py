"""The rooms MCP server: lets Claude use the booking system in fake_api.py."""

from datetime import date
from typing import Annotated

import httpx2
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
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


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True))
async def list_bookings(day: date | None = None) -> list[dict]:
    """List every meeting room with its bookings. Give a day to see only that day."""
    params = {"day": day.isoformat()} if day else {}
    async with httpx2.AsyncClient(base_url=API_URL) as api:
        response = await api.get("/bookings", params=params)
        response.raise_for_status()
        return response.json()


@mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False))
async def book_room(
    room_id: str,
    day: date,
    hour: Annotated[int, Field(ge=0, le=23)],
    title: Annotated[str, Field(min_length=1)],
) -> dict:
    """Book a meeting room for one hour. Get the room_id from find_available_rooms."""
    try:
        async with httpx2.AsyncClient(base_url=API_URL) as api:
            response = await api.post(
                "/bookings",
                json={"room_id": room_id, "day": day.isoformat(), "hour": hour, "title": title},
            )
    except httpx2.RequestError:
        # We never got an answer, so we can't tell whether the room was booked.
        raise ToolError(
            "The booking may or may not have gone through. Do not retry. "
            "Ask the person to check the booking system."
        )

    if response.status_code == 404:
        raise ToolError(f"No room has the ID '{room_id}'. Use find_available_rooms to get a valid room_id.")
    if response.status_code == 409:
        raise ToolError("That room is already booked at that time. Use find_available_rooms to pick another.")
    response.raise_for_status()
    return response.json()


if __name__ == "__main__":
    # Uses stdio: Claude starts this file and talks to it through stdin/stdout,
    # so never print() here. It would corrupt the messages.
    mcp.run()
