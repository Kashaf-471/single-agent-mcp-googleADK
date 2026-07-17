# single-agent-framework

Local-only Google ADK agent project with one normal Python tool and one local Python MCP filesystem tool.

## Setup

1. Create and activate a virtual environment.
2. Install dependencies with `pip install -r requirements.txt`.
3. Add your Gemini API key to `single_agent/.env`.

## Environment

Use local Gemini API auth for now:

```env
GOOGLE_GENAI_USE_VERTEXAI=False
GOOGLE_API_KEY=replace_with_your_gemini_api_key
```

## Run

```bash
adk run single_agent
```

If you want the browser UI instead:

```bash
adk web
```

The filesystem MCP server is limited to the project directory containing `single_agent/`.

## VS Code

Use the workspace task `Run ADK agent` to launch the agent from the editor, or `Open ADK web UI` for the browser interface.

## Test The MCP Server

```powershell
.\venv\Scripts\python.exe -c "import asyncio, sys; from mcp import ClientSession, StdioServerParameters; from mcp.client.stdio import stdio_client; async def main():\n    params = StdioServerParameters(command=sys.executable, args=['single_agent/filesystem_server.py']);\n    async with stdio_client(params) as (read, write):\n        async with ClientSession(read, write) as session:\n            await session.initialize();\n            result = await session.call_tool('list_allowed_directories', {});\n            print(result.content[0].text)\nasyncio.run(main())"
```

## Test The Agent

```powershell
.\venv\Scripts\adk.exe run single_agent
```

Ask the agent:

- `What is the status of job 123?`
- `List the files in the project directory.`
- `Read README.md.`
