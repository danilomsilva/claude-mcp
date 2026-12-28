# Rooms MCP server

A small [MCP](https://modelcontextprotocol.io) server in Python that lets Claude find and book meeting rooms.

Ask *"Find me a room for 6 people on 2 March 2027 at 10:00 and book it"*, and Claude picks the right tools and does it.

It's a learning project, so the booking system behind it is a small fake API with made-up rooms.

```mermaid
flowchart LR
    you([You]) <--> claude["Claude Code<br/>(MCP client built in)"]
    claude <-->|"MCP over stdio or HTTP"| server["server.py<br/>(MCP server)"]
    server <-->|HTTP| api["fake_api.py<br/>(booking system)"]
    server <--> db[("events.db<br/>(events)")]
```

## What it offers

| Type | Name | What it does |
|---|---|---|
| Tool | `find_available_rooms` | Finds free rooms that fit the group |
| Tool | `list_bookings` | Shows every room and its bookings |
| Tool | `book_room` | Books a room for one hour |
| Tool | `create_event` | Creates an event and returns its `event_id` |
| Tool | `add_room` | Links a room to an event |
| Tool | `list_events` | Lists events, so Claude can find an `event_id` again |
| Tool | `install_on_tablets` | Pretends to run a slow job, with progress updates |
| Resource | `agenda://spring-workshop` | A workshop agenda to attach to a chat |
| Prompt | `book_team_meeting` | A saved request to book a team meeting |

## How a booking works

```mermaid
sequenceDiagram
    actor You
    participant Claude as Claude Code
    participant Server as server.py
    participant API as fake_api.py

    You->>Claude: Find me a room for 6 people and book it
    Claude->>Server: find_available_rooms
    Server->>API: GET /rooms/available
    API-->>Server: Free rooms
    Server-->>Claude: Each room's id, name and capacity
    Claude->>Server: book_room
    Server->>API: POST /bookings
    alt The room is still free
        API-->>Server: Booking confirmed
        Server-->>Claude: The booking
        Claude-->>You: Your room is booked
    else Someone else has just booked it
        API-->>Server: 409 Conflict
        Server-->>Claude: Error that says to pick another room
    end
```

## Run it

You need [uv](https://docs.astral.sh/uv/) and [Claude Code](https://claude.com/claude-code). The commands below are for Windows PowerShell.

**1. Install**

```powershell
git clone https://github.com/danilomsilva/claude-mcp.git
cd claude-mcp
uv venv --python 3.12
uv pip install -r requirements.txt
```

**2. Start the fake booking system, and leave it running**

```powershell
.\.venv\Scripts\python.exe fake_api.py
```

**3. In a second terminal, start Claude Code in the project folder**

```powershell
claude
```

Approve the `rooms` server when asked. It's already set up in `.mcp.json`, and Claude Code starts it for you.

On macOS or Linux, use `.venv/bin/python` instead of `.venv/Scripts/python.exe`, in `.mcp.json` too.

## Try it

- "Which rooms are free for 6 people on 2 March 2027 at 14:00?"
- "Show me all rooms and when they're booked."
- "Create an event called Spring workshop and add the Boyne and Shannon rooms."
- `@rooms:agenda://spring-workshop what time is lunch?`
- `/rooms:book_team_meeting 2027-03-01 14:00`

Bookings are kept in memory, so restarting `fake_api.py` clears them. Events are saved in a local `events.db` file.

## Other ways to run the server

**Test the tools by hand with the MCP Inspector** (needs Node.js):

```powershell
npx @modelcontextprotocol/inspector .\.venv\Scripts\python.exe server.py
```

**Run it at a URL with Streamable HTTP:**

```powershell
.\.venv\Scripts\python.exe server.py --http
claude mcp add --transport http rooms-http http://localhost:8000/mcp   # in another terminal
```

The server has no sign-in, so add that before hosting it anywhere public.

## What it demonstrates

- **Separate read and write tools**, so lookups can be always allowed while bookings still need approval
- **Descriptions written for Claude**, including what each tool can't do
- **Errors Claude can act on**, such as not retrying a booking that may have gone through
- **Input limits in the type hints**, so bad values are refused before any code runs
- **Passing an ID between tools**, so Claude can pick up an event in a later chat
- **Progress updates**, so slow tools don't time out

Built while taking Claude Academy's [Build an MCP server](https://academy.claude.com/courses/build-an-mcp-server) course.
