"""The rooms MCP server: lets Claude use the booking system in fake_api.py."""

import asyncio
import logging
import sqlite3
import sys
import uuid
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import Annotated

import httpx2
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

API_URL = "http://127.0.0.1:9000"

# Events are saved in a file, so they survive restarts and every copy of the server sees them.
EVENTS_DB = Path(__file__).with_name("events.db")

mcp = MCPServer("rooms")
logger = logging.getLogger("rooms")

# The pretend tablets outside the meeting rooms, and how long each install takes.
TABLET_COUNT = 5
SECONDS_PER_TABLET = 3

# Input types shared by the tools. Claude reads each description.
Day = Annotated[date, Field(description="Date as YYYY-MM-DD, for example 2027-03-02.")]
Hour = Annotated[int, Field(ge=0, le=23, description="Start hour on a 24-hour clock (2 p.m. is 14).")]


BOOKING_UNCERTAIN = (
    "The booking may or may not have gone through. Do not retry. "
    "Use list_bookings to check, or ask the person to check the booking system."
)


async def look_up(path: str, params: dict) -> list[dict]:
    """Read from the booking API, turning failures into errors Claude can act on."""
    try:
        async with httpx2.AsyncClient(base_url=API_URL) as api:
            response = await api.get(path, params=params)
            response.raise_for_status()
            return response.json()
    except httpx2.RequestError:
        logger.exception("Could not reach the booking API")
        raise ToolError(
            "The booking system can't be reached, so no rooms were checked. "
            "Tell the person, and ask them to check that it is running."
        )
    except httpx2.HTTPStatusError:
        logger.exception("The booking API returned an error")
        raise ToolError(
            "The booking system had a problem on its side, so no rooms were checked. "
            "Changing the inputs won't help. Tell the person to try again later."
        )


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True))
async def find_available_rooms(
    day: Day,
    hour: Hour,
    people: Annotated[int, Field(ge=1, description="How many people will attend.")],
) -> list[dict]:
    """Find meeting rooms that are free for one hour and big enough for the group.

    Use this when someone needs a room, and always before book_room.
    Returns each room's id, name and capacity. An empty list means nothing suitable is free.
    It checks one start hour at a time and knows nothing about equipment such as screens.
    """
    return await look_up(
        "/rooms/available",
        {"day": day.isoformat(), "hour": hour, "people": people},
    )


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True))
async def list_bookings(day: Day | None = None) -> list[dict]:
    """List every meeting room with its existing bookings (day, start hour and title).

    Use this to see the schedule or check whether a booking exists.
    Give a day to see only that day, or leave it out to see all bookings.
    To find a free room for a group, use find_available_rooms instead.
    It does not show who made a booking.
    """
    return await look_up("/bookings", {"day": day.isoformat()} if day else {})


@mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False))
async def book_room(
    room_id: Annotated[str, Field(description="The room's id from find_available_rooms, for example shannon.")],
    day: Day,
    hour: Hour,
    title: Annotated[str, Field(min_length=1, description="What the meeting is about.")],
) -> dict:
    """Book a meeting room for one hour, starting on the hour.

    Use this only when someone asks to book, after getting the room_id from find_available_rooms.
    For a longer meeting, book each hour separately.
    It cannot cancel or change a booking, and it does not send invitations.
    """
    try:
        async with httpx2.AsyncClient(base_url=API_URL) as api:
            response = await api.post(
                "/bookings",
                json={"room_id": room_id, "day": day.isoformat(), "hour": hour, "title": title},
            )
    except httpx2.RequestError:
        # We never got an answer, so we can't tell whether the room was booked.
        logger.exception("No answer from the booking API")
        raise ToolError(BOOKING_UNCERTAIN)

    if response.status_code == 404:
        raise ToolError(f"No room has the ID '{room_id}'. Use find_available_rooms to get a valid room_id.")
    if response.status_code == 409:
        raise ToolError("That room is already booked at that time. Use find_available_rooms to pick another.")
    if response.is_error:
        logger.error("Booking failed with status %s", response.status_code)
        raise ToolError(BOOKING_UNCERTAIN)
    return response.json()


def open_events_db() -> sqlite3.Connection:
    db = sqlite3.connect(EVENTS_DB)
    db.execute("CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, name TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS event_rooms (event_id TEXT, room_id TEXT, PRIMARY KEY (event_id, room_id))")
    return db


@mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False))
def create_event(name: Annotated[str, Field(min_length=1, description="The event's name.")]) -> dict:
    """Create an event that can use several rooms, and return its event_id.

    Pass the event_id to add_room to add rooms. The event starts with no rooms.
    Events don't expire. This tool does not book any rooms.
    """
    event_id = str(uuid.uuid4())
    with closing(open_events_db()) as db, db:
        db.execute("INSERT INTO events VALUES (?, ?)", (event_id, name))
    return {"event_id": event_id, "name": name}


@mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False))
async def add_room(
    event_id: Annotated[str, Field(description="The event_id from create_event or list_events.")],
    room_id: Annotated[str, Field(description="The room's id, for example shannon.")],
) -> dict:
    """Add a room to an event's list of rooms.

    Get the event_id from create_event, or from list_events if the event already exists.
    This does not book the room: use book_room for that. It cannot remove a room.
    """
    room_ids = [room["id"] for room in await look_up("/bookings", {})]
    if room_id not in room_ids:
        raise ToolError(f"No room has the ID '{room_id}'. Use one of: {', '.join(room_ids)}.")
    with closing(open_events_db()) as db, db:
        if not db.execute("SELECT 1 FROM events WHERE id = ?", (event_id,)).fetchone():
            raise ToolError(f"No event has the ID '{event_id}'. Use list_events to find the right event_id.")
        db.execute("INSERT OR IGNORE INTO event_rooms VALUES (?, ?)", (event_id, room_id))
    return {"event_id": event_id, "room_id": room_id}


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True))
def list_events() -> list[dict]:
    """List all events with their event_id, name and rooms.

    Use this to find the event_id of an event created earlier, such as in another conversation.
    """
    with closing(open_events_db()) as db:
        events = db.execute("SELECT id, name FROM events ORDER BY name").fetchall()
        rooms = db.execute("SELECT event_id, room_id FROM event_rooms ORDER BY room_id").fetchall()
    return [
        {"event_id": id, "name": name, "rooms": [room for event, room in rooms if event == id]}
        for id, name in events
    ]


@mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False))
async def install_on_tablets(
    version: Annotated[str, Field(min_length=1, description="App version to install, for example 2.1.")],
    ctx: Context,
) -> str:
    """Install a version of the booking app on all the meeting room tablets.

    Use this only when someone asks to update the tablets. It takes about 15 seconds.
    It always updates every tablet: it cannot update just one.
    This is a practice tool, so it only pretends to install.
    """
    for tablet in range(1, TABLET_COUNT + 1):
        await asyncio.sleep(SECONDS_PER_TABLET)  # Stands in for the real install.
        # Each update restarts Claude Code's idle timer, so it doesn't give up on us.
        await ctx.report_progress(tablet, TABLET_COUNT, f"{tablet} of {TABLET_COUNT} tablets done")
    return f"Version {version} is installed on all {TABLET_COUNT} tablets (pretend install)."


@mcp.resource("agenda://spring-workshop", mime_type="text/markdown")
async def spring_workshop_agenda() -> str:
    """The agenda for the spring workshop: date, room and session times."""
    # Runs every time someone attaches it, so they always get the latest version.
    async with httpx2.AsyncClient(base_url=API_URL) as api:
        response = await api.get("/agendas/spring-workshop")
        response.raise_for_status()
        return response.text


@mcp.prompt()
def book_team_meeting(day: str, time: str) -> str:
    """Book a team meeting. Give the day and start time without extra spaces, for example 2027-03-01 14:00."""
    return (
        f"Find a meeting room for 8 people on {day} at {time} and book it for one hour "
        'with the title "Team meeting". If several rooms are free, choose the smallest one that fits. '
        "If none is free, don't book anything: tell me, and suggest another time that day."
    )


if __name__ == "__main__":
    if "--http" in sys.argv:
        # Runs by itself at http://localhost:8000/mcp, and apps connect to that URL.
        mcp.run(transport="streamable-http")
    else:
        # Uses stdio: Claude starts this file and talks to it through stdin/stdout,
        # so never print() here. It would corrupt the messages.
        mcp.run()
