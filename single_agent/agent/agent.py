from __future__ import annotations

import os
import sys

from dotenv import load_dotenv
from google.adk.agents.llm_agent import LlmAgent
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters


load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))


def get_status(job_id: str) -> dict:
    """Returns the status of a job by ID."""
    return {"job_id": job_id, "status": "running"}


PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if os.name == "nt":
    filesystem_command = sys.executable
    filesystem_args = [
        os.path.join(os.path.dirname(__file__), "filesystem_server.py"),
        PROJECT_ROOT,
    ]
else:
    filesystem_command = sys.executable
    filesystem_args = [
        os.path.join(os.path.dirname(__file__), "filesystem_server.py"),
        PROJECT_ROOT,
    ]


root_agent = LlmAgent(
    model="gemini-2.5-flash",
    name="single_agent",
    instruction=(
        "Help the user check job statuses using the get_status tool. "
        "When the user asks about files, use the filesystem MCP tools: "
        "list_allowed_directories to confirm the allowed root, then "
        "list_directory, read_text_file, read_multiple_files, search_files, "
        "directory_tree, get_file_info, or create_directory as needed."
    ),
    tools=[
        get_status,
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command=filesystem_command,
                    args=filesystem_args,
                ),
                timeout=5,
            ),
            tool_filter=[
                "read_file",
                "read_text_file",
                "read_multiple_files",
                "list_directory",
                "list_directory_with_sizes",
                "directory_tree",
                "search_files",
                "get_file_info",
                "list_allowed_directories",
            ],
        ),
    ],
)
