# Claude Pro adapter

Use `course_chat_model` to send a request through Claude Code and receive a
LangChain chat message.

## Install and prepare

Install the latest release:

```bash
python -m pip install --upgrade cosc-651-core
```

Rerun this command to get the latest release.

Claude Code must already be installed and authenticated. Follow the official
[Claude Code setup instructions](https://code.claude.com/docs/en/setup).
The adapter uses your CLI login or the `CLAUDE_CODE_OAUTH_TOKEN` supplied by your
environment.

## Send a request

```python
from cosc651_core import course_chat_model

model = course_chat_model()

reply = model.invoke("Welcome a new COSC-651 student in one sentence.")

print(reply.text)
```

`course_chat_model()` checks that the `claude` command is available and returns a
`ClaudeProChat` model. Calling `invoke` sends the request and uses your Claude
account's usage allowance.

## Choose the model and timeout

The factory defaults to `sonnet`. Pass another Claude Code model name to select it:

```python
from cosc651_core import course_chat_model

model = course_chat_model("haiku")
```

Construct `ClaudeProChat` directly when you need to change the timeout:

```python
from cosc651_core import ClaudeProChat

model = ClaudeProChat(model="sonnet", timeout=180)
```

The timeout defaults to 120 seconds per CLI attempt. A timed-out attempt is
retried once.

## Use a tool

`bind_tools` gives Claude the tool descriptions. Claude returns proposed calls in
`reply.tool_calls`; your code runs those tools and returns their results in
`ToolMessage` objects.

This example reads the bundled date policy. It keeps the conversation in
`messages` and allows three model invocations.

```python
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.tools import tool

from cosc651_core import course_chat_model, load_yaml


@tool
def read_date_policy() -> str:
    """Return the course's date-handling rules."""
    return "\n".join(load_yaml("documents/date-policy.yaml")["rules"])


tools = {read_date_policy.name: read_date_policy}
model = course_chat_model().bind_tools(list(tools.values()))

messages = [
    HumanMessage("Read the date policy and state which date formats an import accepts.")
]

for _ in range(3):
    reply = model.invoke(messages)
    messages.append(reply)

    if not reply.tool_calls:
        print(reply.text)
        break

    for call in reply.tool_calls:
        result = tools[call["name"]].invoke(call["args"])

        messages.append(ToolMessage(content=result, tool_call_id=call["id"]))
else:
    raise RuntimeError("No final reply after three invocations.")
```

Each tool result carries the ID of the call it answers. Keeping those messages
lets the next invocation read the tool's result before replying.

## Read the response

`invoke` returns a LangChain `AIMessage`:

| Field | Contents |
| --- | --- |
| `text` | The reply as text |
| `tool_calls` | Proposed tool names, arguments and call IDs |
| `usage_metadata` | Input, output and total token counts; input includes cached tokens |
| `response_metadata` | The selected model and the CLI's `duration_ms` value |

Usage and duration describe the final CLI response. Earlier retry attempts are
not added to those fields.
