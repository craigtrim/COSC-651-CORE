"""Use your Claude Pro plan as a LangChain chat model.

course_chat_model() returns a LangChain chat model that sends each request
through the Claude Code command line (`claude -p`), signed in with your own
Claude Pro login. No API key is involved, so requests count against your plan.

On your own computer, install Claude Code and sign in once. In Google Colab,
store the token printed by `claude setup-token` as a Colab secret named
CLAUDE_CODE_OAUTH_TOKEN. Without a terminal, create_token() in setup_token.py
makes the same token from a notebook cell
(https://github.com/craigtrim/COSC-651-CORE/issues/1).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from collections.abc import Iterable, Mapping, Sequence
from typing import Any
from uuid import uuid4

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable
from langchain_core.utils.function_calling import convert_to_openai_tool

DEFAULT_SYSTEM = "You are a helpful assistant."

# Claude Code tells Claude the real date, which doesn't match the dates in the course's cases.
DATE_INSTRUCTION = "Go by the dates in the conversation. Ignore the real date."

TOOL_INSTRUCTIONS = """A program can run these tools for you:

{tools}

Reply with one JSON object and nothing else. To have the program run tools, reply:
{{"answer": "", "tool_calls": [{{"name": "tool_name", "args": {{"arg_name": "value"}}}}]}}
The program sends back the results. When you need no more tools, reply:
{{"answer": "your reply", "tool_calls": []}}"""


def course_chat_model(model: str = "sonnet") -> ClaudeProChat:
    """Return a LangChain chat model that uses your Claude Pro login."""
    if shutil.which("claude") is None:
        raise RuntimeError(
            "Install Claude Code first: https://code.claude.com/docs/en/setup"
        )
    return ClaudeProChat(model=model)


class ClaudeProChat(BaseChatModel):
    """A LangChain chat model backed by `claude -p` and your Claude Pro plan."""

    model: str = "sonnet"
    timeout: float = 120

    @property
    def _llm_type(self) -> str:
        return "claude-pro-cli"

    def bind_tools(self, tools: Sequence[Any], **kwargs: Any) -> Runnable[Any, Any]:
        """Attach tools so Claude can ask for them, as other LangChain models do."""
        return self.bind(
            tools=[convert_to_openai_tool(tool) for tool in tools], **kwargs
        )

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        tools: list[dict[str, Any]] | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        system = "\n\n".join(
            m.content for m in messages if isinstance(m, SystemMessage)
        )
        system = f"{system or DEFAULT_SYSTEM}\n\n{DATE_INSTRUCTION}"
        prompt = _transcript(m for m in messages if not isinstance(m, SystemMessage))

        if not tools:
            reply = _run_claude(prompt, system, self.model, self.timeout)
            message = AIMessage(content=reply["result"])
        else:
            specs = [tool["function"] for tool in tools]
            system += "\n\n" + TOOL_INSTRUCTIONS.format(
                tools=json.dumps(specs, indent=2)
            )
            # Ask again if a reply is garbled, up to three times.
            for _ in range(3):
                reply = _run_claude(prompt, system, self.model, self.timeout)
                parts = _read_reply(reply["result"])
                if parts:
                    break
            answer, calls = parts or (reply["result"], [])
            message = AIMessage(content=answer, tool_calls=calls)

        message.response_metadata = {
            "model": self.model,
            "duration_ms": reply.get("duration_ms"),
        }
        message.usage_metadata = _tokens(reply.get("usage", {}))
        return ChatResult(generations=[ChatGeneration(message=message)])


def _tokens(usage: Mapping[str, Any]) -> dict[str, int]:
    """Count the tokens Claude read and wrote, including any it reused from its cache."""
    read = sum(
        usage.get(key) or 0
        for key in (
            "input_tokens",
            "cache_creation_input_tokens",
            "cache_read_input_tokens",
        )
    )
    wrote = usage.get("output_tokens") or 0
    return {"input_tokens": read, "output_tokens": wrote, "total_tokens": read + wrote}


def _transcript(messages: Iterable[BaseMessage]) -> str:
    """Write the conversation as plain text, because `claude -p` takes one prompt."""
    lines = []
    for message in messages:
        if isinstance(message, HumanMessage):
            lines.append(f"User: {message.text}")
        elif isinstance(message, AIMessage):
            if message.text:
                lines.append(f"Assistant: {message.text}")
            for call in message.tool_calls:
                lines.append(
                    f"Assistant asked for {call['name']}({json.dumps(call['args'])}), "
                    f"id {call['id']}"
                )
        elif isinstance(message, ToolMessage):
            lines.append(f"Tool result for id {message.tool_call_id}: {message.text}")
    return "\n\n".join(lines)


def _read_reply(text: str) -> tuple[str, list[dict[str, Any]]] | None:
    """Split Claude's JSON reply into an answer and tool calls. Return None if it's garbled."""
    for start in (i for i, char in enumerate(text) if char == "{"):
        try:
            reply, _ = json.JSONDecoder().raw_decode(text[start:])
            if not {"answer", "tool_calls"} & set(reply):
                continue
            calls = [
                {
                    "name": c["name"],
                    "args": c.get("args") or {},
                    "id": f"call_{uuid4().hex[:8]}",
                    "type": "tool_call",
                }
                for c in reply.get("tool_calls") or []
            ]
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        answer = str(reply.get("answer") or "")
        return (answer, calls) if answer or calls else None
    garbled = not text.strip() or "<parameter" in text or "tool_calls" in text
    return None if garbled else (text, [])


def _run_claude(
    prompt: str,
    system: str,
    model: str,
    timeout: float,
    *,
    token: str | None = None,
) -> dict[str, Any]:
    """Run one `claude -p` request with no built-in tools, settings or saved session."""
    command = [
        shutil.which("claude"),
        "-p",
        "--output-format",
        "json",
        "--model",
        model,
        "--tools",
        "",
        "--setting-sources",
        "",
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--no-session-persistence",
    ]

    # Leave out API keys so the request uses your Claude Pro login.
    skip = {"ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDECODE"}
    env = {key: value for key, value in os.environ.items() if key not in skip}
    # check_token() passes a token that isn't saved anywhere yet
    # (https://github.com/craigtrim/COSC-651-CORE/issues/1).
    if token is not None:
        env["CLAUDE_CODE_OAUTH_TOKEN"] = token

    with tempfile.TemporaryDirectory() as folder:
        # A file, because a long list of tools is too long for a command line.
        system_file = os.path.join(folder, "system.txt")
        with open(system_file, "w", encoding="utf-8") as file:
            file.write(system)
        command += ["--system-prompt-file", system_file]
        for last_try in (False, True):
            try:
                result = subprocess.run(
                    command,
                    input=prompt,
                    cwd=folder,
                    env=env,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=timeout,
                )
                break
            except subprocess.TimeoutExpired:
                if last_try:
                    raise RuntimeError(
                        f"claude -p took longer than {timeout} seconds, twice."
                    ) from None
    try:
        reply = json.loads(result.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(
            f"claude -p failed: {result.stderr.strip() or result.stdout.strip()}"
        ) from None
    if result.returncode or reply.get("is_error"):
        raise RuntimeError(f"claude -p failed: {reply.get('result')}")
    return reply
