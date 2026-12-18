"""Offline checks for the agent, tool dispatch and configuration."""

import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import agent
from tools import memory, web


def tool_call(name, **kwargs):
    function = SimpleNamespace(name=name, arguments=json.dumps(kwargs))
    return SimpleNamespace(id="call-1", function=function)


def response(reason, **kwargs):
    choice = SimpleNamespace(finish_reason=reason, message=SimpleNamespace(**kwargs))
    return SimpleNamespace(choices=[choice])


class AgentTests(unittest.TestCase):
    def test_tool_schemas_match_dispatch(self):
        names = [tool["function"]["name"] for tool in agent.TOOLS]
        self.assertCountEqual(names, agent.TOOL_REGISTRY.keys())
        self.assertLessEqual(agent.APPROVAL_REQUIRED, set(names))

    def test_arithmetic_and_errors(self):
        self.assertEqual(agent.calculate("-(2 + 3)**2 / 5"), {"result": -5})
        for expression in ("1 / 0", "2 ** 1001", "hello", "3 +"):
            with self.subTest(expression=expression):
                self.assertIn("error", agent.calculate(expression))

    def test_invalid_tool_arguments(self):
        call = tool_call("calculate")
        for arguments in ("{", "[]"):
            call.function.arguments = arguments
            self.assertIn("error", json.loads(agent.dispatch(call)))

    def test_unknown_tool_returns_error(self):
        result = json.loads(agent.dispatch(tool_call("unknown")))
        self.assertIn("error", result)

    @patch("agent.get_client")
    def test_model_receives_matching_tool_result(self, client):
        create = client.return_value.chat.completions.create
        call = tool_call("calculate", expression="6 * 7")
        create.side_effect = [
            response("tool_calls", tool_calls=[call]),
            response("stop", content="42"),
        ]
        with redirect_stderr(io.StringIO()) as log:
            self.assertEqual(agent.run_agent("What is six times seven?"), "42")
        self.assertNotIn("6 * 7", log.getvalue())
        result = create.call_args.kwargs["messages"][-1]
        self.assertEqual(result["tool_call_id"], call.id)
        self.assertEqual(json.loads(result["content"]), {"result": 42})

    def test_notes_require_approval_before_writing(self):
        call = tool_call("save_note", title="Test Note", content="Hello")
        with TemporaryDirectory() as directory, redirect_stdout(io.StringIO()):
            notes = Path(directory) / "notes"
            with patch.object(memory, "NOTES_DIR", notes):
                with patch("builtins.input", return_value="no"):
                    self.assertEqual(
                        json.loads(agent.dispatch(call))["status"], "cancelled"
                    )
                self.assertFalse(notes.exists())
                self.assertEqual(memory.search_notes("hello"), {"notes": []})
                with patch("builtins.input", return_value="yes"):
                    agent.dispatch(call)
                self.assertEqual(
                    memory.search_notes("hello")["notes"], ["test_note.md"]
                )
                self.assertEqual(memory.read_note("test_note.md")["content"], "Hello")

    def test_notes_use_markdown_filenames(self):
        self.assertIn("error", memory.read_note("file.txt"))
        self.assertIn("error", memory.save_note("nested/name", "text"))

    @patch.dict(os.environ, {"OPENROUTER_API_KEY": ""})
    def test_missing_model_key(self):
        agent.get_client.cache_clear()
        with self.assertRaisesRegex(ValueError, "OPENROUTER_API_KEY"):
            agent.get_client()

    @patch.dict(os.environ, {"SERPER_API_KEY": ""})
    @patch("tools.web.requests.post")
    def test_missing_search_key_skips_request(self, post):
        self.assertIn("SERPER_API_KEY", web.web_search("query")["error"])
        post.assert_not_called()

    @patch.dict(os.environ, {"SERPER_API_KEY": "test-key"})
    @patch("tools.web.requests.post")
    def test_search_uses_header(self, post):
        post.return_value.json.return_value = {"organic": []}
        self.assertEqual(web.web_search("query"), {"results": []})
        self.assertEqual(post.call_args.kwargs["headers"]["X-API-KEY"], "test-key")
        self.assertEqual(post.call_args.kwargs["json"], {"q": "query"})
