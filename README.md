# COSC-651: Core

[![PyPI version](https://img.shields.io/pypi/v/cosc-651-core)](https://pypi.org/project/cosc-651-core/)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://pypi.org/project/cosc-651-core/)
[![CI](https://github.com/craigtrim/COSC-651-CORE/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/craigtrim/COSC-651-CORE/actions/workflows/ci.yml)
[![License](https://img.shields.io/pypi/l/cosc-651-core)](https://github.com/craigtrim/COSC-651-CORE/blob/master/LICENSE)
[![Documentation](https://github.com/craigtrim/COSC-651-CORE/actions/workflows/docs.yml/badge.svg?branch=master)](https://craigtrim.github.io/COSC-651-CORE/)

Shared Python support and public lab data for COSC-651, Agentic AI at Maryville University: the course's Claude Pro adapter and the JSON and YAML files the labs use. The notebooks and unfinished student work are in [COSC-651-LABS](https://github.com/craigtrim/COSC-651-LABS), and the [documentation](https://craigtrim.github.io/COSC-651-CORE/) covers setup, adapter usage and the resource API. The first adapter and data were extracted from [COSC-651-LABS at `faaffe1`](https://github.com/craigtrim/COSC-651-LABS/tree/faaffe109cb67522016e0c6cb16f89aa80355068).

## Install

Use Python 3.11 or later, and run this again to get the latest adapter and bundled data:

```bash
python -m pip install --upgrade cosc-651-core
```

## Use the Claude Pro adapter

Claude Code must already be installed and signed in with your own account. The adapter uses that CLI session, or a `CLAUDE_CODE_OAUTH_TOKEN` from your environment. Follow the [Claude Code authentication instructions](https://code.claude.com/docs/en/authentication) and the course setup guide.

```python
from cosc651_core import course_chat_model

model = course_chat_model()
reply = model.invoke("Welcome a new COSC-651 student in one sentence.")

print(reply.text)
```

The default model is `sonnet`; pass a model name to `course_chat_model` to choose another. Requests count against your Claude account's usage limits, and installing the package makes none. The adapter exposes LangChain's chat-model interface and passes the course's tool requests through Claude Code, with the same prompts, CLI options and retry behavior as the adapter the labs shipped with.

## Create a token in Colab

<!-- https://github.com/craigtrim/COSC-651-CORE/issues/1 -->
If you can't run `claude setup-token` in a terminal on your own computer, create the token from a Colab cell instead. Install Claude Code in the notebook first; the optional notebook `week-00/COSC-651-Claude-Token.ipynb` in COSC-651-LABS has every step.

```python
from cosc651_core import check_token, create_token

token = create_token()
print(check_token(token))
```

`create_token()` shows the Claude sign-in link, asks for the code the sign-in page gives you and returns the token without printing or storing it. `check_token()` replies `ready` when the token works. It runs on Linux and macOS, Colab included. See [Create a token in Colab](https://craigtrim.github.io/COSC-651-CORE/setup-token/) for saving the token as a Colab secret.

## Read course data

Resource names are relative to the package's data directory and work from any working directory:

```python
from cosc651_core import load_json, load_yaml, read_text

cases = load_json("store/week-03-cases.json")
policy = load_yaml("store/policies/refunds.yaml")
api_url = read_text("store/api-url.txt").strip()
```

When another library needs a filesystem path, use it inside the context:

```python
from cosc651_core import data_file

with data_file("documents/date-policy.yaml") as path:
    policy_text = path.read_text(encoding="utf-8")
```

The bundled files include public cases, policies, reply rules and scoring fixtures. Expected answers belong in evaluation, outside model requests. Archived policies stay available where the labs use them to test policy selection. Colab setup, Claude Code installation, student implementations and outputs, and private instructor material are not part of this package.

## Develop

From a virtual environment in a checkout:

```bash
python -m pip install -e ".[dev]"
python -m pytest
python -m ruff check .
python -m ruff format --check .
python -m build
```

The tests run offline and make no Claude requests. Release checks also install the built wheel outside the checkout and inspect its bundled resources. See [CHANGELOG.md](https://github.com/craigtrim/COSC-651-CORE/blob/master/CHANGELOG.md) for changes. The package is released under the [MIT license](https://github.com/craigtrim/COSC-651-CORE/blob/master/LICENSE).
