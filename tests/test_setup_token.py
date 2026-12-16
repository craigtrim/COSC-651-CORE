# Tests for create_token() and check_token():
# https://github.com/craigtrim/COSC-651-CORE/issues/1

import os
import subprocess
import sys
from pathlib import Path

import pytest

from cosc651_core import check_token, create_token, setup_token

posix_only = pytest.mark.skipif(os.name != "posix", reason="needs a pseudo-terminal")

LINK = "https://claude.ai/oauth/authorize?code=true&client_id=test-client&state=s1"
TOKEN = "sk-ant-oat01-Test_token-0123456789abcdefABCDEF"
CODE = "test-code-0123#state-s1"

# Stands in for `claude setup-token`: a CSI sequence, the link inside an OSC 8
# hyperlink, the paste prompt, then the token once a code arrives. The link
# arrives in two writes, split inside its query string, to check that a read
# ending partway through it isn't taken as the whole link.
FAKE_CLAUDE = """#!{python}
import os
import sys
import time

mode = os.environ["FAKE_SETUP"]
out = sys.stdout
out.write("\\x1b[2J\\x1b[HOpening the browser\\n")
if {{"CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY"}} & os.environ.keys():
    out.write("The child saw an older token or an API key.\\n")
    out.flush()
    sys.exit(1)
if mode == "no-link":
    out.write("Sign-in is unavailable right now.\\n")
    out.flush()
    sys.exit(1)
link = {link!r}
split = link.index("&")
out.write("\\x1b]8;;" + link[:split])
out.flush()
time.sleep(0.5)
out.write(link[split:] + "\\x1b\\\\" + link + "\\x1b]8;;\\x1b\\\\\\n")
out.write("Paste code here if prompted > ")
out.flush()
code = sys.stdin.readline().strip()
with open(os.environ["FAKE_LOG"], "w", encoding="utf-8") as log:
    log.write(code)
if mode == "no-token":
    out.write("\\nOAuth error: invalid code\\n")
    out.flush()
    sys.stdin.readline()
    sys.exit(1)
out.write("\\nYour OAuth token (valid for 1 year):\\n\\n" + {token!r} + "\\n\\n")
out.write("export CLAUDE_CODE_OAUTH_TOKEN=<token>\\n")
out.flush()
"""


@pytest.fixture
def fake_claude(monkeypatch, tmp_path):
    script = tmp_path / "claude"
    script.write_text(
        FAKE_CLAUDE.format(python=sys.executable, link=LINK, token=TOKEN),
        encoding="utf-8",
    )
    script.chmod(0o755)
    log = tmp_path / "code.txt"
    monkeypatch.setattr(setup_token.shutil, "which", lambda command: str(script))
    monkeypatch.setattr("builtins.input", lambda prompt="": CODE)
    monkeypatch.setenv("FAKE_LOG", str(log))
    monkeypatch.setenv("FAKE_SETUP", "ok")
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "older-token-placeholder")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-api-placeholder")
    return log


@posix_only
def test_create_token_returns_the_token_without_printing_it(fake_claude, capsys):
    assert create_token(link_timeout=10, token_timeout=10) == TOKEN

    assert fake_claude.read_text(encoding="utf-8") == CODE
    shown = capsys.readouterr().out
    assert LINK in shown
    assert "Paste the code from the sign-in page below" in shown
    assert "Token created." in shown
    assert TOKEN not in shown


@posix_only
def test_create_token_reports_the_screen_when_no_link_appears(fake_claude, monkeypatch):
    monkeypatch.setenv("FAKE_SETUP", "no-link")

    with pytest.raises(RuntimeError, match="Sign-in is unavailable right now"):
        create_token(link_timeout=1, token_timeout=1)


@posix_only
def test_create_token_reports_the_screen_when_no_token_comes_back(
    fake_claude, monkeypatch
):
    monkeypatch.setenv("FAKE_SETUP", "no-token")

    with pytest.raises(RuntimeError, match="invalid code"):
        create_token(link_timeout=10, token_timeout=1)
    assert fake_claude.read_text(encoding="utf-8") == CODE


@posix_only
def test_create_token_stops_when_no_code_is_pasted(fake_claude, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda prompt="": "  ")

    with pytest.raises(RuntimeError, match="No code was pasted"):
        create_token(link_timeout=10, token_timeout=1)


def test_create_token_requires_claude_code(monkeypatch):
    monkeypatch.setattr(setup_token.shutil, "which", lambda command: None)

    with pytest.raises(RuntimeError, match="Install Claude Code first:"):
        create_token()


def test_create_token_points_windows_users_to_the_terminal(monkeypatch):
    monkeypatch.setattr(setup_token.shutil, "which", lambda command: "claude")
    monkeypatch.setattr(setup_token.os, "name", "nt")

    with pytest.raises(RuntimeError, match="claude setup-token"):
        create_token()


def test_check_token_sends_the_token_to_claude(monkeypatch):
    calls = []

    def run(prompt, system, model, timeout, *, token=None):
        calls.append((prompt, model, timeout, token))
        return {"result": "ready"}

    monkeypatch.setattr(setup_token.shutil, "which", lambda command: "claude")
    monkeypatch.setattr(setup_token, "_run_claude", run)

    assert check_token(" test-token\n") == "ready"
    assert calls == [("Reply with the single word ready.", "sonnet", 120, "test-token")]


@pytest.mark.parametrize("token", [None, "", "  "])
def test_check_token_rejects_a_missing_token(token):
    with pytest.raises(ValueError, match="no token"):
        check_token(token)


def test_importing_the_package_loads_no_terminal_modules():
    shown = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys, cosc651_core; print(sorted({'pty', 'termios'} & set(sys.modules)))",
        ],
        capture_output=True,
        text=True,
        check=True,
        cwd=Path(__file__).parent,
    )

    assert shown.stdout.strip() == "[]"
