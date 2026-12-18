# CodeScout

A Python research assistant that searches the web, reads academic papers, and saves findings as local Markdown notes. CodeScout uses the OpenAI Python SDK to talk to OpenRouter. A small Python loop handles tool calls and asks for approval before writing a note.

```console
$ python agent.py "Find a paper on fabric defect detection and summarize its main result."
```

## Quick start

Use Python 3.12 and run the commands below from a terminal. The examples assume you work inside the `CodeScout` directory.

```sh
git clone https://github.com/rahul102046/code-scout.git
cd code-scout/CodeScout
python -m venv .venv
```

Activate the environment and copy the template on first setup. Skip the copy if you already have a `.env` file.

| Shell | Activate | Create the settings file |
| --- | --- | --- |
| Windows PowerShell | `.\.venv\Scripts\Activate.ps1` | `Copy-Item .env.example .env` |
| macOS or Linux | `source .venv/bin/activate` | `cp .env.example .env` |

```sh
python -m pip install -r requirements.txt
```

Add your keys to `.env` using the names in [the template](CodeScout/.env.example). You can also set them in your shell.

| Variable | When you need it |
| --- | --- |
| `OPENROUTER_API_KEY` | Required for every model request. Get a key from [OpenRouter](https://openrouter.ai/keys). |
| `SERPER_API_KEY` | Only required for web search. Get a key from [Serper](https://serper.dev/). |

## Try it

```sh
python agent.py "Calculate (18 + 24) * 3."
python agent.py "Save a note titled Reading List with the text FlashAttention."
python agent.py "Find my Reading List note and read it back."
```

Running `python agent.py` without a question starts the original three-step notes demo. Each question starts a fresh conversation. Notes persist in `notes/` under the current working directory.

Before saving a note, CodeScout displays the title and contents. Enter `yes` to proceed. Saving the same title again replaces the existing file.

## How a request works

1. [The agent](CodeScout/agent.py) sends the question and [nine tool definitions](CodeScout/tools/schemas.py) to OpenRouter.
2. The model returns an answer or requests one or more tools. The agent checks the tool name and arguments, then runs the corresponding Python function.
3. The agent sends each result back with its tool call ID. The loop ends on a final answer or after eight model calls.

| Module | Tools | What they do |
| --- | --- | --- |
| [Web](CodeScout/tools/web.py) | `web_search`, `web_fetch` | Search with Serper and extract page text with Trafilatura. |
| [Papers](CodeScout/tools/papers.py) | `paper_search`, `read_paper` | Search Hugging Face Papers and retrieve available Markdown by arXiv ID. |
| [Memory](CodeScout/tools/memory.py) | `save_note`, `search_notes`, `read_note` | Write, search, and read Markdown files. |
| [Local tools](CodeScout/tools/local.py) | `calculate`, `get_weather` | Evaluate basic arithmetic and return fixed sample weather data. |

**Privacy and usage.** The SDK authenticates model requests with the OpenRouter key. Web searches send the query and a separate API key to Serper. Tool results, including retrieved note text, can become part of the next model request. Keep sensitive information out of prompts and notes. The [ignore rules](.gitignore) exclude local credentials and notes from Git.

## Run the tests

```sh
python -m unittest discover -s tests -v
```

The [offline tests](CodeScout/tests/test_agent.py) use mock API responses and temporary notes. They require the Python dependencies but no API keys.

## Author

Built by [Rahul](https://github.com/rahul102046) to explore tool calling, agent loops, and persistent notes.
