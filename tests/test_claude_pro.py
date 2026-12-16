import json
import re
import subprocess
from pathlib import Path

import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool

from cosc651_core import claude_pro


@pytest.fixture(autouse=True)
def isolated_cli(monkeypatch, tmp_path):
    environment = {
        "TEMP": str(tmp_path),
        "TMP": str(tmp_path),
        "CLAUDE_CODE_OAUTH_TOKEN": "test-oauth-placeholder",
        "ANTHROPIC_API_KEY": "test-api-placeholder",
        "ANTHROPIC_AUTH_TOKEN": "test-auth-placeholder",
        "CLAUDECODE": "test-parent-placeholder",
        "COURSE_TEST_SETTING": "keep-this-setting",
    }
    monkeypatch.setattr(claude_pro.os, "environ", environment)
    monkeypatch.setattr(claude_pro.tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(claude_pro.shutil, "which", lambda command: "test-claude.exe")

    def unexpected_subprocess(*args, **kwargs):
        pytest.fail("An offline adapter test attempted an unconfigured CLI call.")

    monkeypatch.setattr(claude_pro.subprocess, "run", unexpected_subprocess)


@pytest.mark.parametrize("name", ["sonnet", "haiku"])
def test_factory_preserves_model_choice(name):
    model = claude_pro.course_chat_model(name)

    assert isinstance(model, claude_pro.ClaudeProChat)
    assert model.model == name
    assert model._llm_type == "claude-pro-cli"
    assert claude_pro.course_chat_model().model == "sonnet"


def test_factory_requires_installed_cli(monkeypatch):
    monkeypatch.setattr(claude_pro.shutil, "which", lambda command: None)

    with pytest.raises(RuntimeError, match="Install Claude Code first:"):
        claude_pro.course_chat_model()


def test_plain_invoke_preserves_system_messages_and_usage(monkeypatch):
    calls = []

    def run(prompt, system, model, timeout):
        calls.append((prompt, system, model, timeout))
        return {
            "result": "Your order is ready.",
            "duration_ms": 31,
            "usage": {
                "input_tokens": 3,
                "cache_creation_input_tokens": 4,
                "cache_read_input_tokens": 5,
                "output_tokens": 6,
            },
        }

    monkeypatch.setattr(claude_pro, "_run_claude", run)
    model = claude_pro.ClaudeProChat(model="haiku", timeout=9)

    reply = model.invoke(
        [
            SystemMessage(content="Follow the store policy."),
            SystemMessage(content="Keep the reply short."),
            HumanMessage(content="Where is my order?"),
        ]
    )

    assert isinstance(reply, AIMessage)
    assert reply.content == "Your order is ready."
    assert reply.response_metadata["model"] == "haiku"
    assert reply.response_metadata["duration_ms"] == 31
    assert reply.usage_metadata == {
        "input_tokens": 12,
        "output_tokens": 6,
        "total_tokens": 18,
    }
    assert calls == [
        (
            "User: Where is my order?",
            "Follow the store policy.\n\nKeep the reply short.\n\n"
            + claude_pro.DATE_INSTRUCTION,
            "haiku",
            9,
        )
    ]


def test_invoke_without_system_message_uses_default(monkeypatch):
    calls = []

    def run(prompt, system, model, timeout):
        calls.append((prompt, system))
        return {"result": "Welcome."}

    monkeypatch.setattr(claude_pro, "_run_claude", run)

    reply = claude_pro.ClaudeProChat().invoke("Hello")

    assert reply.content == "Welcome."
    assert reply.usage_metadata == {
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
    }
    assert calls == [
        ("User: Hello", f"{claude_pro.DEFAULT_SYSTEM}\n\n{claude_pro.DATE_INSTRUCTION}")
    ]


def test_bound_tool_and_tool_result_use_real_langchain_messages(monkeypatch):
    @tool
    def read_policy(topic: str) -> str:
        """Read the current store policy for one topic."""
        return f"Policy for {topic}"

    calls = []
    results = iter(
        [
            {
                "answer": "",
                "tool_calls": [{"name": "read_policy", "args": {"topic": "refunds"}}],
            },
            {"answer": "The refund policy applies.", "tool_calls": []},
        ]
    )

    def run(prompt, system, model, timeout):
        calls.append((prompt, system))
        return {"result": json.dumps(next(results))}

    monkeypatch.setattr(claude_pro, "_run_claude", run)
    bound = claude_pro.ClaudeProChat().bind_tools([read_policy])
    question = HumanMessage(content="Can I get a refund?")

    request = bound.invoke([question])

    assert isinstance(request, AIMessage)
    assert request.content == ""
    assert len(request.tool_calls) == 1
    call = request.tool_calls[0]
    assert call["name"] == "read_policy"
    assert call["args"] == {"topic": "refunds"}
    assert call["type"] == "tool_call"
    assert re.fullmatch(r"call_[0-9a-f]{8}", call["id"])
    assert "Read the current store policy for one topic." in calls[0][1]
    assert '"topic"' in calls[0][1]

    result = ToolMessage(
        content=read_policy.invoke(call["args"]), tool_call_id=call["id"]
    )
    answer = bound.invoke([question, request, result])

    assert answer.content == "The refund policy applies."
    assert answer.tool_calls == []
    assert calls[1][0] == (
        "User: Can I get a refund?\n\n"
        'Assistant asked for read_policy({"topic": "refunds"}), '
        f"id {call['id']}\n\n"
        f"Tool result for id {call['id']}: Policy for refunds"
    )


def test_tool_reply_retries_garbled_output_at_most_three_times(monkeypatch):
    results = iter(
        [
            "<parameter>refunds",
            "bad tool_calls output",
            '{"answer": "Try the refund policy.", "tool_calls": []}',
        ]
    )
    calls = []

    def run(*args):
        calls.append(args)
        return {"result": next(results)}

    monkeypatch.setattr(claude_pro, "_run_claude", run)
    bound = claude_pro.ClaudeProChat().bind_tools(
        [
            {
                "name": "read_policy",
                "description": "Read one policy.",
                "parameters": {"type": "object", "properties": {}},
            }
        ]
    )

    reply = bound.invoke("Read the refund policy.")

    assert reply.content == "Try the refund policy."
    assert len(calls) == 3
    assert calls[0] == calls[1] == calls[2]


def test_tool_reply_keeps_last_raw_output_when_retries_are_exhausted(monkeypatch):
    calls = []

    def run(*args):
        calls.append(args)
        return {"result": "unreadable tool_calls"}

    monkeypatch.setattr(claude_pro, "_run_claude", run)
    bound = claude_pro.ClaudeProChat().bind_tools(
        [
            {
                "name": "read_policy",
                "description": "Read one policy.",
                "parameters": {"type": "object", "properties": {}},
            }
        ]
    )

    reply = bound.invoke("Read the refund policy.")

    assert reply.content == "unreadable tool_calls"
    assert reply.tool_calls == []
    assert len(calls) == 3


@pytest.mark.parametrize(
    ("text", "answer"),
    [
        ("A plain reply.", "A plain reply."),
        ('Before JSON:\n{"answer": "Done.", "tool_calls": []}\n', "Done."),
    ],
)
def test_reply_parser_accepts_existing_supported_reply_shapes(text, answer):
    assert claude_pro._read_reply(text) == (answer, [])


def test_cli_uses_isolated_directory_prompt_file_and_pro_environment(
    monkeypatch, tmp_path
):
    calls = []

    def run(command, **kwargs):
        folder = Path(kwargs["cwd"])
        system_file = Path(command[-1])

        assert folder.parent == tmp_path
        assert system_file == folder / "system.txt"
        assert system_file.read_text(encoding="utf-8") == "Policy: café."
        assert {key: value for key, value in kwargs.items() if key != "env"} == {
            "input": "Customer: résumé.",
            "cwd": str(folder),
            "capture_output": True,
            "text": True,
            "encoding": "utf-8",
            "timeout": 17,
        }
        assert {
            "TEMP": str(tmp_path),
            "TMP": str(tmp_path),
            "CLAUDE_CODE_OAUTH_TOKEN": "test-oauth-placeholder",
            "COURSE_TEST_SETTING": "keep-this-setting",
        }.items() <= kwargs["env"].items()
        assert (
            not {
                "ANTHROPIC_API_KEY",
                "ANTHROPIC_AUTH_TOKEN",
                "CLAUDECODE",
            }
            & kwargs["env"].keys()
        )
        assert command == [
            "test-claude.exe",
            "-p",
            "--output-format",
            "json",
            "--model",
            "haiku",
            "--tools",
            "",
            "--setting-sources",
            "",
            "--strict-mcp-config",
            "--disable-slash-commands",
            "--no-session-persistence",
            "--system-prompt-file",
            str(system_file),
        ]
        assert "test-oauth-placeholder" not in command
        calls.append(folder)
        return subprocess.CompletedProcess(
            command, 0, '{"result": "Reply.", "usage": {"input_tokens": 2}}', ""
        )

    monkeypatch.setattr(claude_pro.subprocess, "run", run)

    reply = claude_pro._run_claude("Customer: résumé.", "Policy: café.", "haiku", 17)

    assert reply == {"result": "Reply.", "usage": {"input_tokens": 2}}
    assert len(calls) == 1
    assert not calls[0].exists()
    assert claude_pro.os.environ["ANTHROPIC_API_KEY"] == "test-api-placeholder"


# check_token() signs the request in with a token passed as an argument:
# https://github.com/craigtrim/COSC-651-CORE/issues/1
def test_cli_signs_in_with_a_token_passed_as_an_argument(monkeypatch):
    environments = []

    def run(command, **kwargs):
        environments.append(kwargs["env"])
        assert "new-token" not in command
        return subprocess.CompletedProcess(command, 0, '{"result": "ready"}', "")

    monkeypatch.setattr(claude_pro.subprocess, "run", run)

    reply = claude_pro._run_claude("Question", "System", "sonnet", 5, token="new-token")

    assert reply == {"result": "ready"}
    assert environments[0]["CLAUDE_CODE_OAUTH_TOKEN"] == "new-token"
    assert environments[0]["COURSE_TEST_SETTING"] == "keep-this-setting"
    assert not {"ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"} & environments[0].keys()
    assert claude_pro.os.environ["CLAUDE_CODE_OAUTH_TOKEN"] == "test-oauth-placeholder"


@pytest.mark.parametrize("timeouts", [1, 2])
def test_cli_retries_one_timeout_then_cleans_up(monkeypatch, timeouts):
    folders = []

    def run(command, **kwargs):
        folders.append(Path(kwargs["cwd"]))
        assert (folders[-1] / "system.txt").is_file()

        if len(folders) <= timeouts:
            raise subprocess.TimeoutExpired(command, kwargs["timeout"])

        return subprocess.CompletedProcess(command, 0, '{"result": "Reply."}', "")

    monkeypatch.setattr(claude_pro.subprocess, "run", run)

    if timeouts == 2:
        with pytest.raises(
            RuntimeError, match="claude -p took longer than 5 seconds, twice"
        ):
            claude_pro._run_claude("Question", "System", "sonnet", 5)
    else:
        assert claude_pro._run_claude("Question", "System", "sonnet", 5) == {
            "result": "Reply."
        }

    assert len(folders) == 2
    assert folders[0] == folders[1]
    assert not folders[0].exists()


@pytest.mark.parametrize(
    ("returncode", "stdout", "stderr", "message"),
    [
        (1, '{"result": "Rate limit."}', "", "Rate limit."),
        (0, '{"result": "Sign in first.", "is_error": true}', "", "Sign in first."),
        (1, "Not JSON.", "Bad settings.\n", "Bad settings."),
        (0, "Not JSON.", "", "Not JSON."),
    ],
)
def test_cli_reports_errors_and_removes_prompt_directory(
    monkeypatch, returncode, stdout, stderr, message
):
    folders = []

    def run(command, **kwargs):
        folders.append(Path(kwargs["cwd"]))
        return subprocess.CompletedProcess(command, returncode, stdout, stderr)

    monkeypatch.setattr(claude_pro.subprocess, "run", run)

    with pytest.raises(RuntimeError, match=re.escape(f"claude -p failed: {message}")):
        claude_pro._run_claude("Question", "System", "sonnet", 5)

    assert len(folders) == 1
    assert not folders[0].exists()
