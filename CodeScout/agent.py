"""Run CodeScout from the command line or call run_agent() from Python."""

import argparse
import json
import os
import sys
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from openai import AuthenticationError, OpenAI

from tools.local import calculate, get_weather
from tools.memory import read_note, save_note, search_notes
from tools.papers import paper_search, read_paper
from tools.schemas import TOOLS
from tools.web import web_fetch, web_search

load_dotenv(Path(__file__).with_name(".env"))

MODEL = "deepseek/deepseek-v4-flash"
MAX_ITERATIONS = 8


@lru_cache(maxsize=1)
def get_client() -> OpenAI:
    """Create the shared client only when a model request is needed."""
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "Set OPENROUTER_API_KEY in CodeScout/.env or your environment."
        )
    return OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)


TOOL_REGISTRY = {
    "get_weather": get_weather,
    "calculate": calculate,
    "web_search": web_search,
    "web_fetch": web_fetch,
    "paper_search": paper_search,
    "read_paper": read_paper,
    "save_note": save_note,
    "search_notes": search_notes,
    "read_note": read_note,
}
APPROVAL_REQUIRED = {"save_note"}


def dispatch(tool_call) -> str:
    """Execute a tool_call from the API response and return a JSON result string."""
    name = tool_call.function.name

    try:
        arguments = json.loads(tool_call.function.arguments or "{}")
    except json.JSONDecodeError as e:
        return json.dumps({"error": f"Bad arguments JSON: {e}"})

    if not isinstance(arguments, dict):
        return json.dumps({"error": "Tool arguments must be a JSON object."})
    if name not in TOOL_REGISTRY:
        return json.dumps({"error": f"Unknown tool: {name}"})

    try:
        if name in APPROVAL_REQUIRED:
            print("\n" + "=" * 60)
            print(f"Tool: {name}")
            print(f"Arguments: {arguments}")
            print("=" * 60)

            approval = input("Approve this tool call? (yes/no): ").strip().lower()

            if approval != "yes":
                return json.dumps(
                    {
                        "status": "cancelled",
                        "message": "Tool execution cancelled by user.",
                    }
                )

        result = TOOL_REGISTRY[name](**arguments)

        return json.dumps(result)
    except (TypeError, ValueError, OSError, AttributeError, KeyError) as e:
        return json.dumps({"error": str(e)})


def run_agent(user_message: str) -> str:
    """Drive the tool-call loop for one user message until the model returns a final answer."""
    client = get_client()
    messages = [
        {
            "role": "system",
            "content": """
            You are Code Scout, an autonomous AI research assistant.

            Use the available tools whenever needed.

            After receiving tool results:
            - Analyze the information.
            - Answer the user's question.
            - Do NOT repeatedly call the same tool unless more information is absolutely necessary.
            - Prefer producing a final answer once sufficient information has been collected.
            """,
        },
        {"role": "user", "content": user_message},
    ]

    for _ in range(MAX_ITERATIONS):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
        )
        message = response.choices[0].message
        finish_reason = response.choices[0].finish_reason

        if finish_reason == "tool_calls":
            # Appended as the raw message object (not a dict) since it needs
            # to carry .tool_calls back to the API on the next turn.
            messages.append(message)

            for tool_call in message.tool_calls:
                print(
                    f"[tool call] {tool_call.function.name}",
                    file=sys.stderr,
                )
                result_json = dispatch(tool_call)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result_json,
                    }
                )
            continue

        if finish_reason == "stop":
            return message.content

        # Anything other than "stop" or "tool_calls" (length, content_filter,
        # etc.) means the model isn't going to hand back a usable answer.
        return f"[Agent stopped: unexpected finish_reason '{finish_reason}']"

    return f"[Agent stopped after {MAX_ITERATIONS} iterations without a final answer]"


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask CodeScout a question.")
    parser.add_argument(
        "query", nargs="?", help="Omit to run the three sample note queries."
    )
    args = parser.parse_args()
    queries = (
        [args.query]
        if args.query
        else [
            "Save a note titled 'Python' saying Python supports object-oriented programming.",
            "Find my Python note.",
            "Read my Python note.",
        ]
    )

    try:
        for query in queries:
            print(f"Query: {query}")
            print(f"Answer: {run_agent(query)}")
    except AuthenticationError:
        sys.exit("OpenRouter rejected the API key. Check OPENROUTER_API_KEY.")
    except ValueError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
