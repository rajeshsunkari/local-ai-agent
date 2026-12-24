"""
Standalone MCP Client for the Restaurant Review RAG Project.

Examples:
    python mcp/mcp_client.py --query "Do they sell biryani?" --limit 5
    python mcp/mcp_client.py --statistics
"""

import argparse
import asyncio
import json
import sys

from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# --------------------------------------------------
# 1. Configuration
# --------------------------------------------------

# Locate the MCP server in the same directory
SERVER_FILE = Path(__file__).resolve().with_name(
    "mcp_server.py"
)

# Locate the local-ai-agent project root
PROJECT_ROOT = SERVER_FILE.parent.parent


# --------------------------------------------------
# 2. Display MCP Tool Results
# --------------------------------------------------

def display_result(result):

    """
    Display the response returned by an MCP tool.
    """

    if result.isError:
        print("MCP tool returned an error.")

    # Handle structured results when available
    structured = getattr(
        result,
        "structuredContent",
        None
    )

    if structured is not None:

        print(
            json.dumps(
                structured,
                indent=2,
                ensure_ascii=False
            )
        )

        return

    # Handle text-based results
    for item in result.content:

        if item.type == "text":

            try:

                parsed = json.loads(item.text)

                print(
                    json.dumps(
                        parsed,
                        indent=2,
                        ensure_ascii=False
                    )
                )

            except json.JSONDecodeError:

                print(item.text)


# --------------------------------------------------
# 3. MCP Client Execution
# --------------------------------------------------

async def run_client(
    query=None,
    limit=5,
    statistics=False
):

    """
    Connect to the MCP server and execute tools.
    """

    if not SERVER_FILE.exists():

        raise FileNotFoundError(
            f"MCP server not found: {SERVER_FILE}"
        )

    # Configure the MCP server subprocess
    server_params = StdioServerParameters(

        command=sys.executable,

        args=[
            str(SERVER_FILE)
        ],

        cwd=str(PROJECT_ROOT)
    )

    # Establish MCP communication
    async with stdio_client(server_params) as (
        read,
        write
    ):

        async with ClientSession(
            read,
            write
        ) as session:

            # Initialize MCP session
            await session.initialize()

            print("Connected to MCP server.")

            # --------------------------------------
            # Discover Available Tools
            # --------------------------------------

            available_tools = await session.list_tools()

            print("\nAvailable MCP tools:")

            for tool in available_tools.tools:

                print(f"- {tool.name}")

            # --------------------------------------
            # Select Tool
            # --------------------------------------

            if statistics:

                tool_name = "get_review_statistics"

                arguments = {}

            else:

                tool_name = "search_restaurant_reviews"

                arguments = {
                    "query": query,
                    "limit": limit
                }

            # --------------------------------------
            # Execute Tool
            # --------------------------------------

            print(f"\nExecuting tool: {tool_name}\n")

            result = await session.call_tool(
                tool_name,
                arguments=arguments
            )

            # --------------------------------------
            # Display Results
            # --------------------------------------

            display_result(result)


# --------------------------------------------------
# 4. Command-Line Arguments
# --------------------------------------------------

def main():

    parser = argparse.ArgumentParser(
        description="Restaurant Review MCP Client"
    )

    parser.add_argument(
        "--query",
        type=str,
        default="What do customers say about pizza?",
        help="Natural-language search query"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=5,
        help="Maximum number of reviews to retrieve"
    )

    parser.add_argument(
        "--statistics",
        action="store_true",
        help="Retrieve restaurant review statistics"
    )

    args = parser.parse_args()

    if not 1 <= args.limit <= 10:
        parser.error("--limit must be between 1 and 10")

    if not args.statistics and not args.query.strip():
        parser.error("--query cannot be empty")

    asyncio.run(
        run_client(
            query=args.query,
            limit=args.limit,
            statistics=args.statistics
        )
    )


# --------------------------------------------------
# 5. Application Entry Point
# --------------------------------------------------

if __name__ == "__main__":

    main()