from __future__ import annotations

import json
from pathlib import Path

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent
from mcp.types import Tool


PROJECT_ROOT = Path(__file__).resolve().parent.parent
server = Server("single-agent-filesystem")


def _resolve_allowed_path(requested_path: str) -> Path:
    path = Path(requested_path).expanduser()
    if not path.is_absolute():
        path = (PROJECT_ROOT / path).resolve()
    else:
        path = path.resolve()

    try:
        path.relative_to(PROJECT_ROOT)
    except ValueError as exc:
        raise ValueError("Path is outside the allowed project directory") from exc

    return path


def _format_entry(path: Path) -> str:
    return f"[DIR] {path.name}" if path.is_dir() else f"[FILE] {path.name}"


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="list_allowed_directories",
            description="List the directories this server is allowed to access.",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="list_directory",
            description="List files and folders in a directory inside the project.",
            inputSchema={
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        ),
        Tool(
            name="read_text_file",
            description="Read a text file inside the project.",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "head": {"type": "integer"},
                    "tail": {"type": "integer"},
                },
                "required": ["path"],
            },
        ),
        Tool(
            name="read_multiple_files",
            description="Read multiple text files inside the project.",
            inputSchema={
                "type": "object",
                "properties": {"paths": {"type": "array", "items": {"type": "string"}}},
                "required": ["paths"],
            },
        ),
        Tool(
            name="search_files",
            description="Search for files within the project.",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "pattern": {"type": "string"},
                    "excludePatterns": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["path", "pattern"],
            },
        ),
        Tool(
            name="directory_tree",
            description="Return a JSON tree of a project directory.",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "excludePatterns": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["path"],
            },
        ),
        Tool(
            name="get_file_info",
            description="Return basic metadata for a project file or directory.",
            inputSchema={
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        ),
        Tool(
            name="create_directory",
            description="Create a directory inside the project.",
            inputSchema={
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    if name == "list_allowed_directories":
        return [TextContent(type="text", text=f"Allowed directories:\n{PROJECT_ROOT}")]

    if name == "list_directory":
        directory = _resolve_allowed_path(arguments["path"])
        entries = sorted(directory.iterdir(), key=lambda item: item.name.lower())
        return [TextContent(type="text", text="\n".join(_format_entry(entry) for entry in entries))]

    if name == "read_text_file":
        file_path = _resolve_allowed_path(arguments["path"])
        content = file_path.read_text(encoding="utf-8")
        lines = content.splitlines()
        head = arguments.get("head")
        tail = arguments.get("tail")
        if head is not None and tail is not None:
            raise ValueError("Cannot specify both head and tail")
        if head is not None:
            content = "\n".join(lines[: int(head)])
        elif tail is not None:
            content = "\n".join(lines[-int(tail) :])
        return [TextContent(type="text", text=content)]

    if name == "read_multiple_files":
        results: list[dict[str, str]] = []
        for path in arguments["paths"]:
            resolved = _resolve_allowed_path(path)
            results.append({"path": str(resolved), "content": resolved.read_text(encoding="utf-8")})
        return [TextContent(type="text", text=json.dumps(results, indent=2))]

    if name == "search_files":
        base_path = _resolve_allowed_path(arguments["path"])
        pattern = arguments["pattern"]
        exclude_patterns = arguments.get("excludePatterns") or []
        matches: list[str] = []
        for candidate in base_path.rglob("*"):
            relative = candidate.relative_to(base_path).as_posix()
            if any(Path(relative).match(exclude) for exclude in exclude_patterns):
                continue
            if candidate.match(pattern) or candidate.name == pattern:
                matches.append(str(candidate))
        return [TextContent(type="text", text="\n".join(matches) if matches else "No matches found")]

    if name == "directory_tree":
        root = _resolve_allowed_path(arguments["path"])
        exclude_patterns = arguments.get("excludePatterns") or []

        def build_tree(current: Path) -> list[dict[str, object]]:
            items: list[dict[str, object]] = []
            for entry in sorted(current.iterdir(), key=lambda item: item.name.lower()):
                relative = entry.relative_to(root).as_posix()
                if any(Path(relative).match(exclude) for exclude in exclude_patterns):
                    continue
                node: dict[str, object] = {
                    "name": entry.name,
                    "type": "directory" if entry.is_dir() else "file",
                }
                if entry.is_dir():
                    node["children"] = build_tree(entry)
                items.append(node)
            return items

        return [TextContent(type="text", text=json.dumps(build_tree(root), indent=2))]

    if name == "get_file_info":
        target = _resolve_allowed_path(arguments["path"])
        stat = target.stat()
        info = {
            "path": str(target),
            "size": stat.st_size,
            "is_directory": target.is_dir(),
            "is_file": target.is_file(),
            "modified_time": stat.st_mtime,
        }
        return [TextContent(type="text", text=json.dumps(info, indent=2))]

    if name == "create_directory":
        directory = _resolve_allowed_path(arguments["path"])
        directory.mkdir(parents=True, exist_ok=True)
        return [TextContent(type="text", text=f"Successfully created directory {directory}")]

    raise ValueError(f"Unknown tool: {name}")


async def main() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    import anyio

    anyio.run(main)
