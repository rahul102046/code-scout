"""
Tool-calling agent built on the OpenAI SDK's native function-calling interface.

Exposes two tools to the model (weather lookup, arithmetic) and drives the
request/response loop until the model produces a final answer instead of
another tool call.
"""

import os
import sys
import json
from openai import OpenAI
from dotenv import load_dotenv
from tools.web import web_search, web_fetch
from tools.papers import paper_search, read_paper
from tools.memory import (
    save_note,
    search_notes,
    read_note,
)

load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.environ["OPENROUTER_API_KEY"],
)

MODEL ="deepseek/deepseek-v4-flash"

# JSON schemas describing each tool to the model. The "description" fields
# double as prompting -- they're the model's only signal for when to call a
# tool versus answer from its own knowledge, so they're written directively
# ("Always call this tool") rather than as neutral documentation.
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": (
                "Returns the current weather for a given city. "
                "Call this whenever the user asks about weather, temperature, or climate. "
                "Do not guess weather. Always call this tool."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "The city name, e.g. 'Delhi' or 'San Francisco'",
                    },
                    "unit": {
                        "type": "string",
                        "enum": ["celsius", "fahrenheit"],
                        "description": "Temperature unit. Default to celsius.",
                    },
                },
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": (
                "Evaluates a mathematical expression and returns the result. "
                "Use this for any arithmetic the user asks about. "
                "Pass the expression as a string, e.g. '1337 * 42 + 7'."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "A Python arithmetic expression, e.g. '100 / 4 + 3'",
                    }
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": (
                "Search the web for up-to-date information. "
                "Use this whenever the user asks about recent events, "
                "current facts, or information not likely to be in the model's knowledge."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query."
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_fetch",
            "description": (
                "Download a webpage and extract its main textual content. "
                "Use this after web_search when the search snippet is not enough "
                "to answer the user's question or when a detailed summary of a "
                "specific webpage is needed."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The URL of the webpage to fetch."
                    }
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "paper_search",
            "description": (
                "Search academic papers from Hugging Face Papers. "
                "Use this when the user asks for research papers, "
                "scientific literature, or academic publications."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query."
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_paper",
            "description": (
                "Read the full content of an academic paper from Hugging Face Papers. "
                "Use this after paper_search when the paper's abstract is not enough "
                "or when the user asks for a summary or detailed explanation."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "arxiv_id": {
                        "type": "string",
                        "description": (
                            "The arXiv paper ID returned by paper_search, "
                            "for example '2205.14135'."
                        )
                    }
                },
                "required": ["arxiv_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "save_note",
            "description": (
                "Save information as a Markdown note. "
                "Use this whenever the user asks you to remember, save, or store information "
                "for future use."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "The title of the note."
                    },
                    "content": {
                        "type": "string",
                        "description": "The content to save in the note."
                    }
                },
                "required": ["title", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_notes",
            "description": (
                "Search saved notes by filename or content. "
                "Use this when the user asks about previously saved notes or stored information."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query."
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_note",
            "description": (
                "Read the contents of a previously saved note. "
                "Use this after search_notes when you need the full note content."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string",
                        "description": (
                            "The filename of the note returned by search_notes, "
                            "for example 'flashattention.md'."
                        )
                    }
                },
                "required": ["filename"]
            }
        }
    }   
]

# Fixture data standing in for a real weather API. Keyed so repeated calls
# for the same city stay consistent within a session instead of drifting.
_FAKE_WEATHER = {
    "tokyo": {"temperature_c": 24, "condition": "partly cloudy"},
    "london": {"temperature_c": 17, "condition": "light rain"},
    "delhi": {"temperature_c": 34, "condition": "hazy sun"},
    "san francisco": {"temperature_c": 18, "condition": "foggy"},
}


def get_weather(city: str, unit: str = "celsius") -> dict:
    key = city.strip().lower()
    data = _FAKE_WEATHER.get(key, {"temperature_c": 22, "condition": "clear skies"})

    temp_c = data["temperature_c"]
    if unit == "fahrenheit":
        temperature = round(temp_c * 9 / 5 + 32, 1)
    else:
        unit = "celsius"
        temperature = temp_c

    return {
        "city": city,
        "temperature": temperature,
        "unit": unit,
        "condition": data["condition"],
    }


def calculate(expression: str) -> dict:
    # Empty __builtins__ blocks import()/open()/etc. so a malicious or
    # malformed expression from the model can't reach the filesystem or
    # interpreter internals -- eval() alone is not safe otherwise.
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return {"result": result}
    except Exception as e:
        return {"error": str(e)}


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
APPROVAL_REQUIRED = {
    "save_note",
}
def dispatch(tool_call) -> str:
    """Execute a tool_call from the API response and return a JSON result string."""
    name = tool_call.function.name

    try:
        arguments = json.loads(tool_call.function.arguments or "{}")
    except json.JSONDecodeError as e:
        return json.dumps({"error": f"Bad arguments JSON: {e}"})

    if name not in TOOL_REGISTRY:
        return json.dumps({"error": f"Unknown tool: {name}"})

    try:

        if name in APPROVAL_REQUIRED:

            print("\n" + "=" * 60)
            print(f"Tool: {name}")
            print(f"Arguments: {arguments}")
            print("=" * 60)

            approval = input("Approve this tool call? (yes/no): ").strip().lower()

            if approval.lower() != "yes":
                return json.dumps(
                    {
                        "status": "cancelled",
                        "message": "Tool execution cancelled by user."
                    }
                )

        result = TOOL_REGISTRY[name](**arguments)

    except Exception as e:
        return json.dumps({"error": str(e)})

    return json.dumps(result)


MAX_ITERATIONS = 8


def run_agent(user_message: str) -> str:
    """Drive the tool-call loop for one user message until the model returns a final answer."""
    messages = [
        {"role": "system", "content": """
            You are Code Scout, an autonomous AI research assistant.

            Use the available tools whenever needed.

            After receiving tool results:
            - Analyze the information.
            - Answer the user's question.
            - Do NOT repeatedly call the same tool unless more information is absolutely necessary.
            - Prefer producing a final answer once sufficient information has been collected.
            """},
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
                    f"[tool call] {tool_call.function.name}({tool_call.function.arguments})",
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


if __name__ == "__main__":
    test_queries = [
        "Save a note titled 'Python' saying Python supports object-oriented programming.",
        "Find my Python note.",
        "Read my Python note.",
    ]

    for query in test_queries:
        print(f"\n{'='*60}")
        print(f"Query: {query}")
        print(f"{'='*60}")
        result = run_agent(query)
        print(f"\nFinal answer:\n{result}")