"""
Ollama-powered MCP Agent.

The agent:
1. Connects to the MCP server.
2. Discovers available MCP tools.
3. Sends tool definitions to Ollama.
4. Executes tools selected by the model.
5. Returns tool results to Ollama.
6. Generates a grounded answer.
"""

import argparse
import asyncio
import json
import sys
import urllib.request

from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# --------------------------------------------------
# 1. Configuration
# --------------------------------------------------

MODEL = "qwen2.5:1.5b"

OLLAMA_URL = "http://localhost:11434/api/chat"

SERVER_FILE = Path(__file__).resolve().with_name(
    "mcp_server.py"
)

PROJECT_ROOT = SERVER_FILE.parent.parent


# --------------------------------------------------
# 2. Communicate with Ollama
# --------------------------------------------------

def call_ollama(messages, tools=None):

    payload = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": 0
        }
    }

    if tools is not None:
        payload["tools"] = tools

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    with urllib.request.urlopen(
        request,
        timeout=120
    ) as response:

        return json.loads(
            response.read().decode("utf-8")
        )


# --------------------------------------------------
# 3. Convert MCP Tools to Ollama Format
# --------------------------------------------------

def convert_mcp_tools(mcp_tools):

    ollama_tools = []

    for tool in mcp_tools:

        ollama_tools.append({
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description or "",
                "parameters": tool.inputSchema
            }
        })

    return ollama_tools


# --------------------------------------------------
# 4. Convert MCP Tool Results to Text
# --------------------------------------------------

def format_tool_result(result):

    structured = getattr(
        result,
        "structuredContent",
        None
    )

    if structured is not None:

        return json.dumps(
            structured,
            ensure_ascii=False
        )

    content = []

    for item in result.content:

        if item.type == "text":
            content.append(item.text)

    return "\n".join(content)


def fallback_tool_selection(question):
    """
    Select an MCP tool when Ollama fails to request one.
    """

    question = question.lower()

    statistics_keywords = [
        "average rating",
        "ratings",
        "rating distribution",
        "how many reviews",
        "total reviews",
        "review count"
    ]

    restaurant_keywords = [
        "sell",
        "serve",
        "menu",
        "food",
        "pizza",
        "biryani",
        "quality",
        "taste",
        "customers",
        "reviews",
        "complaints",
        "experience"
    ]

    if any(
        keyword in question
        for keyword in statistics_keywords
    ):
        return {
            "name": "get_review_statistics",
            "arguments": {}
        }

    if any(
        keyword in question
        for keyword in restaurant_keywords
    ):
        return {
            "name": "search_restaurant_reviews",
            "arguments": {
                "query": question,
                "limit": 5
            }
        }

    return None


# --------------------------------------------------
# 5. Agent Execution
# --------------------------------------------------

async def run_agent(question):

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_FILE)],
        cwd=str(PROJECT_ROOT)
    )

    async with stdio_client(server_params) as (
        read,
        write
    ):

        async with ClientSession(
            read,
            write
        ) as session:

            await session.initialize()

            print("\nConnected to MCP server.")

            # Discover MCP tools
            tools_response = await session.list_tools()

            mcp_tools = tools_response.tools

            ollama_tools = convert_mcp_tools(
                mcp_tools
            )

            allowed_tools = {
                tool.name for tool in mcp_tools
            }

            print("\nAvailable tools:")

            for tool in mcp_tools:
                print(f"- {tool.name}")

            # Initialize conversation
            messages = [
                {
                    "role": "system",
                    "content": (
                        "You are a restaurant review assistant. "

                        "You have access to MCP tools that retrieve "
                        "restaurant reviews and calculate review statistics. "

                        "TOOL USAGE RULES: "

                        "1. For questions about ratings, review counts, "
                        "or rating distributions, always call "
                        "get_review_statistics. "

                        "2. For questions about food, menu items, "
                        "pizza quality, customer opinions, complaints, "
                        "or restaurant experiences, always call "
                        "search_restaurant_reviews. "

                        "3. Do not ask the user for permission to search "
                        "when an appropriate tool is available. "

                        "4. For greetings or general conversation, "
                        "respond without calling tools. "

                        "GROUNDING RULES: "

                        "5. Base factual answers only on MCP tool results. "

                        "6. Never invent menu items, ratings, "
                        "or customer experiences. "

                        "7. If retrieved reviews do not contain sufficient "
                        "evidence, clearly state that the information "
                        "cannot be confirmed. "

                        "8. When summarizing customer reviews, "
                        "include source numbers when available. "

                        "9. Do not claim that an item is unavailable "
                        "simply because it is not mentioned in reviews. "
                    )
                },
                {
                    "role": "user",
                    "content": question
                }
            ]

            # Allow a limited number of tool rounds
            for round_number in range(3):

                print(
                    f"\nCalling Ollama: {MODEL}"
                )

                response = await asyncio.to_thread(
                    call_ollama,
                    messages,
                    ollama_tools
                )

                assistant_message = response["message"]

                # Step 1: Read tool calls returned by Ollama
                tool_calls = assistant_message.get(
                    "tool_calls"
                ) or []

                # Step 2: Apply fallback only on the first round
                # when Ollama has not selected a tool.
                if not tool_calls and round_number == 0:

                    fallback = fallback_tool_selection(question)

                    if fallback is not None:

                        print(
                            "\nOllama did not select a tool. "
                            "Applying fallback selection."
                        )

                        tool_calls = [
                            {
                                "function": {
                                    "name": fallback["name"],
                                    "arguments": fallback["arguments"]
                                }
                            }
                        ]

                        # Ensure conversation history reflects
                        # the fallback-generated tool request.
                        assistant_message = {
                            "role": "assistant",
                            "content": "",
                            "tool_calls": tool_calls
                        }

                # Step 3: Return a final answer when no tool is needed
                if not tool_calls:

                    print("\nAgent Answer:\n")
                    print(assistant_message.get("content", ""))

                    return

                # Step 4: Record the assistant tool request
                messages.append(assistant_message)

                # Execute selected tools
                for tool_call in tool_calls:

                    function = tool_call["function"]

                    tool_name = function["name"]

                    arguments = function.get(
                        "arguments",
                        {}
                    )

                    if isinstance(arguments, str):
                        arguments = json.loads(arguments)

                    if tool_name not in allowed_tools:
                        raise ValueError(
                            f"Unknown MCP tool: {tool_name}"
                        )

                    print(
                        f"\nSelected MCP tool: {tool_name}"
                    )

                    print(
                        f"Arguments: {arguments}"
                    )

                    result = await session.call_tool(
                        tool_name,
                        arguments=arguments
                    )
                    tool_result = format_tool_result(result)

                    if (
                        tool_name == "search_restaurant_reviews"
                        and not validate_menu_evidence(
                            question,
                            tool_result
                        )
                    ):

                        print("\nAgent Answer:\n")

                        print(
                            "I couldn't find evidence in the retrieved "
                            "customer reviews confirming whether this "
                            "menu item is available."
                        )

                        return

                    if result.isError:
                        raise RuntimeError(
                            f"MCP tool failed: {tool_result}"
                        )

                    print(
                        "\nMCP tool executed successfully."
                    )

                    # Return tool result to Ollama
                    tool_message = {
                        "role": "tool",
                        "tool_name": tool_name,
                        "content": tool_result
                    }

                    if tool_call.get("id"):
                        tool_message["tool_call_id"] = (
                            tool_call["id"]
                        )

                    messages.append(tool_message)

            # Final response after tool rounds
            response = await asyncio.to_thread(
                call_ollama,
                messages
            )

            print("\nAgent Answer:\n")

            print(
                response["message"].get(
                    "content",
                    ""
                )
            )


# --------------------------------------------------
# 6. Command-Line Interface
# --------------------------------------------------

def main():

    parser = argparse.ArgumentParser(
        description="Ollama-powered MCP Agent"
    )

    parser.add_argument(
        "--query",
        required=True,
        help="Natural-language question"
    )

    args = parser.parse_args()

    asyncio.run(
        run_agent(args.query)
    )


#--------------------------------------------------
# 7. Validate Menu Evidence
#--------------------------------------------------
def validate_menu_evidence(question, tool_result):
    """
    Check whether retrieved reviews explicitly mention
    the requested menu item.

    Returns:
        True  - Evidence found or validation not applicable
        False - No explicit mention found
    """

    question_lower = question.lower()

    menu_items = [
        "biryani",
        "pizza",
        "burger",
        "pasta",
        "salad",
        "sandwich"
    ]

    requested_items = [
        item
        for item in menu_items
        if item in question_lower
    ]

    if not requested_items:
        return True

    # Check only review text, not echoed query fields.
    try:
        data = json.loads(tool_result)

        reviews = data.get("reviews", [])

        review_text = " ".join(
            review.get("review", "")
            for review in reviews
        ).lower()

    except (json.JSONDecodeError, AttributeError):
        return False

    return all(
        item in review_text
        for item in requested_items
    )

if __name__ == "__main__":
    main()