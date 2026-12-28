"""A pretend company booking system. Our MCP server will call this API.

Run it with: python fake_api.py
Bookings live in memory, so restarting clears them.
"""

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

ROOMS = {
    "liffey": {"id": "liffey", "name": "Liffey", "capacity": 4},
    "shannon": {"id": "shannon", "name": "Shannon", "capacity": 8},
    "boyne": {"id": "boyne", "name": "Boyne", "capacity": 20},
}

# Each booking is stored under (room_id, day, hour), so a slot can only be taken once.
bookings: dict[tuple[str, str, int], str] = {}


async def available_rooms(request: Request) -> JSONResponse:
    """GET /rooms/available?day=2027-03-02&hour=10&people=6"""
    try:
        day = request.query_params["day"]
        hour = int(request.query_params["hour"])
        people = int(request.query_params["people"])
    except (KeyError, ValueError):
        return JSONResponse({"error": "day, hour and people are required"}, status_code=400)

    free = [
        room
        for room in ROOMS.values()
        if room["capacity"] >= people and (room["id"], day, hour) not in bookings
    ]
    return JSONResponse(free)


async def create_booking(request: Request) -> JSONResponse:
    """POST /bookings with JSON: room_id, day, hour, title"""
    try:
        body = await request.json()
        room_id, day, title = body["room_id"], body["day"], body["title"]
        hour = int(body["hour"])
    except (KeyError, TypeError, ValueError):
        return JSONResponse({"error": "room_id, day, hour and title are required"}, status_code=400)

    if room_id not in ROOMS:
        return JSONResponse({"error": "room not found"}, status_code=404)
    if (room_id, day, hour) in bookings:
        return JSONResponse({"error": "room already booked"}, status_code=409)

    bookings[(room_id, day, hour)] = title
    return JSONResponse({"room_id": room_id, "day": day, "hour": hour, "title": title}, status_code=201)


app = Starlette(
    routes=[
        Route("/rooms/available", available_rooms),
        Route("/bookings", create_booking, methods=["POST"]),
    ]
)

if __name__ == "__main__":
    # Port 9000, because our MCP server will use 8000 later.
    uvicorn.run(app, host="127.0.0.1", port=9000)
