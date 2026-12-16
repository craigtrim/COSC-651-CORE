# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

@AGENTS.md

This repo is public, and its documentation deploys to GitHub Pages when `docs/` changes reach `master`.

## Commands

The course master's `.venv` does not include this package, so core needs its own (`.venv/` is gitignored). Keep `TEMP` and `TMP` on `D:\claude\tmp`.

```powershell
C:\Python311\python.exe -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
.venv\Scripts\python.exe -m pytest
.venv\Scripts\python.exe -m pytest tests/test_resources.py::test_public_resources_load_without_working_directory_assumptions
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check .
.venv\Scripts\python.exe -m build --outdir D:\claude\tmp\core-dist
.venv\Scripts\python.exe -m twine check --strict D:\claude\tmp\core-dist\*
.venv\Scripts\python.exe -m pip install -r requirements/docs.txt
.venv\Scripts\python.exe -m mkdocs build --strict
```

CI (`.github/workflows/ci.yml`) runs Ruff and the offline tests on Python 3.11 and 3.13, and on 3.11 with the minimum runtime dependencies (`langchain-core==1.0.0`, `PyYAML==6.0.2`). It then builds both distributions, runs `twine check` and imports the installed wheel from outside the checkout. `docs.yml` builds the MkDocs site with `--strict`.

## Architecture

`cosc651_core/__init__.py` re-exports three modules.

- `claude_pro.py`: `course_chat_model()` returns `ClaudeProChat`, a LangChain `BaseChatModel` that runs each request as `claude -p --output-format json` with built-in tools, settings, MCP and session persistence switched off. It removes `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN` from the child environment so the call uses the student's Claude Pro login (`CLAUDE_CODE_OAUTH_TOKEN` in Colab). The conversation is flattened into one plain-text prompt. Tool calling is emulated: with tools bound, the system prompt asks for one JSON object with `answer` and `tool_calls`, and `_read_reply` turns that into `AIMessage.tool_calls`, retrying a garbled reply up to three times. A fixed instruction tells Claude to ignore the real date, because the course cases carry their own.
- `setup_token.py` (https://github.com/craigtrim/COSC-651-CORE/issues/1): `create_token()` runs `claude setup-token` under `pty.fork()` in a 50 by 1000 window, so the link and token never wrap, shows the sign-in link, reads the code with `input()` and returns the longest `sk-ant-oat` match from the escape-stripped output without printing it. The pty modules are imported inside the function, so importing the package works on Windows. `check_token()` sends one request through `_run_claude(..., token=...)`, whose keyword-only `token` sets `CLAUDE_CODE_OAUTH_TOKEN` in the child environment.
- `resources.py`: `read_text`, `load_json`, `load_yaml` and `data_file` read files under `cosc651_core/data/` through `importlib.resources`, rejecting empty, backslash, drive and `..` names.

`src/cosc651_core/data/store/` matches `data/store/` in `../labs`. Releases go to PyPI as `cosc-651-core`; the version is set in `pyproject.toml` and recorded in `CHANGELOG.md`, and `__version__` reads it from installed metadata.
