# COSC-651 Core

[![PyPI version](https://img.shields.io/pypi/v/cosc-651-core)](https://pypi.org/project/cosc-651-core/)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://pypi.org/project/cosc-651-core/)
[![CI](https://github.com/craigtrim/cosc-651-core/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/craigtrim/cosc-651-core/actions/workflows/ci.yml)
[![License](https://img.shields.io/pypi/l/cosc-651-core)](https://github.com/craigtrim/cosc-651-core/blob/master/LICENSE)
[![Documentation](https://github.com/craigtrim/cosc-651-core/actions/workflows/docs.yml/badge.svg?branch=master)](https://craigtrim.github.io/cosc-651-core/)

Shared Python support and public lab data for COSC-651, Agentic AI at Maryville
University. The package contains the course's Claude Pro adapter and the JSON/YAML
files used by the labs.

[Read the documentation](https://craigtrim.github.io/cosc-651-core/) for setup,
adapter usage, and the resource API.

The notebooks and unfinished student work remain in
[COSC-651-Labs](https://github.com/craigtrim/COSC-651-Labs).

The initial adapter and data were extracted from
[COSC-651-Labs at `faaffe1`](https://github.com/craigtrim/COSC-651-Labs/tree/faaffe109cb67522016e0c6cb16f89aa80355068).

## Install

Use Python 3.11 or later:

```bash
python -m pip install cosc-651-core==0.1.0
```

Pin the package version for a course run so its code and bundled data stay
together. An upgrade is an explicit change to that version.

## Use the Claude Pro adapter

Claude Code must already be installed and authenticated with your own account.
The adapter uses that CLI session or a `CLAUDE_CODE_OAUTH_TOKEN` supplied by your
environment. Follow the
[Claude Code authentication instructions](https://code.claude.com/docs/en/authentication)
and the course setup guide.

```python
from cosc651_core import course_chat_model

model = course_chat_model()
reply = model.invoke("Welcome a new COSC-651 student in one sentence.")

print(reply.text)
```

The default model is `sonnet`; pass a model name to `course_chat_model` to select
another. Model requests use your Claude account and its usage limits. Installing
this package makes no model requests.

The adapter exposes LangChain's chat-model interface and translates the course's
tool requests through Claude Code. It preserves the adapter supplied with the
labs, including its prompts, CLI options, and retry behavior.

## Read course data

Resource names are relative to the package's data directory. They work from any
working directory:

```python
from cosc651_core import load_json, load_yaml, read_text

cases = load_json("store/week-03-cases.json")
policy = load_yaml("store/policies/refunds.yaml")
api_url = read_text("store/api-url.txt").strip()
```

When another library needs a filesystem path, keep it inside the context:

```python
from cosc651_core import data_file

with data_file("documents/date-policy.yaml") as path:
    policy_text = path.read_text(encoding="utf-8")
```

The bundled files include public cases, policies, reply rules, and scoring
fixtures. Expected answers belong in evaluation, outside model requests.
Archived policies remain available where the labs use them to test policy
selection.

Colab setup, Claude Code installation, authentication, student implementations,
student run outputs, and private instructor material remain outside this package.

## Develop

From a virtual environment in a checkout:

```bash
python -m pip install -e ".[dev]"
python -m pytest
python -m ruff check .
python -m ruff format --check .
python -m build
```

The tests run offline and make no Claude requests. Release checks also install
the built wheel outside the checkout and inspect its bundled resources.

See [CHANGELOG.md](https://github.com/craigtrim/cosc-651-core/blob/master/CHANGELOG.md)
for changes. The package is released under the
[MIT license](https://github.com/craigtrim/cosc-651-core/blob/master/LICENSE).
