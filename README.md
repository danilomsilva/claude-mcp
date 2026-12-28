# Build an MCP server: learn by building

Hands-on route through the Claude Academy course [Build an MCP server](https://academy.claude.com/courses/build-an-mcp-server) (13 lessons plus a quiz).

**What we build:** `rooms`, a Python MCP server that lets staff find and book meeting rooms by asking Claude.

**How each step works:** build a small piece, run it, note the rule to remember, then tick the box. Each module ends with a mini-quiz.

## Setup

- [x] Create a Python virtual environment and install `mcp[cli]`
- [x] Create a small fake rooms API with test data, so there is something to connect to

## Module 1: Build your first MCP server

- [x] **1. [API, CLI or MCP?](https://academy.claude.com/courses/build-an-mcp-server/choose-how-claude-reaches-your-system)** Decide which fits three short scenarios
- [x] **2. [Build tools around tasks](https://academy.claude.com/courses/build-an-mcp-server/turn-an-apis-operations-into-tools)** Write `find_available_rooms` (read) and `book_room` (write) in `server.py`
- [x] **3. [Test with the MCP Inspector](https://academy.claude.com/courses/build-an-mcp-server/test-a-server-in-the-inspector)** Call both tools, then break one on purpose and diagnose it
- [x] **4. [Add it to Claude Code](https://academy.claude.com/courses/build-an-mcp-server/add-a-server-to-claude-code)** Connect the server and compare `local`, `user` and `project` scopes
- [x] Mini-quiz 1

## Module 2: Help Claude use your tools

- [x] **5. [Write tool descriptions](https://academy.claude.com/courses/build-an-mcp-server/write-a-tool-description)** Say what each tool does, when to use it and what it cannot do
- [x] **6. [Write error messages](https://academy.claude.com/courses/build-an-mcp-server/return-errors-claude-can-act-on)** Use `ToolError` to say what went wrong and what to do next
- [x] Mini-quiz 2

## Module 3: Add resources and prompts

- [ ] **7. [Tool, resource or prompt?](https://academy.claude.com/courses/build-an-mcp-server/choose-a-tool-a-resource-or-a-prompt)** Sort a list of features into the right type
- [ ] **8. [Add a resource](https://academy.claude.com/courses/build-an-mcp-server/add-a-resource)** Expose a workshop agenda that people attach with `@`
- [ ] **9. [Add a prompt](https://academy.claude.com/courses/build-an-mcp-server/add-a-prompt)** Create `book_team_meeting`, run with `/`
- [ ] Mini-quiz 3

## Module 4: Host it for others

- [ ] **10. [Give it a URL](https://academy.claude.com/courses/build-an-mcp-server/run-a-server-over-http)** Run over Streamable HTTP at `http://localhost:8000/mcp`
- [ ] **11. [Choose a sign-in option](https://academy.claude.com/courses/build-an-mcp-server/choose-how-people-sign-in)** Compare no sign-in, API key and OAuth
- [ ] **12. [Pass data between tools](https://academy.claude.com/courses/build-an-mcp-server/keep-state-without-a-session)** Return an `event_id` from `create_event` and use it in `add_room`
- [ ] **13. [Handle long-running tools](https://academy.claude.com/courses/build-an-mcp-server/report-progress-from-a-long-running-tool)** Report progress so the call does not time out
- [ ] Mini-quiz 4

## Finish

- [ ] Full practice quiz covering all 13 lessons
- [ ] Review the weak spots
- [ ] Pass the [course quiz](https://academy.claude.com/courses/build-an-mcp-server/course-quiz)
