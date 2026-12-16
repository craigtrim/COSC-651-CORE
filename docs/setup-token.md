<!-- https://github.com/craigtrim/COSC-651-CORE/issues/1 -->

# Create a token in Colab

The lab notebooks sign in to Claude with a token stored as the Colab secret `CLAUDE_CODE_OAUTH_TOKEN`. Claude Code creates that token with `claude setup-token`, which needs a terminal. If you can't run one on your own computer, on a Chromebook for example, `create_token()` runs the same command from a notebook cell. The optional notebook `week-00/COSC-651-Claude-Token.ipynb` in [COSC-651-LABS](https://github.com/craigtrim/COSC-651-LABS) walks through every step.

The token needs a paid Claude plan, such as Claude Pro, and it lasts a year.

## Install Claude Code and the package

```python
import os

!curl -fsSL https://claude.ai/install.sh | bash
os.environ["PATH"] += ":/root/.local/bin"
%pip install -q --upgrade cosc-651-core
```

## Create the token

```python
from cosc651_core import create_token

token = create_token()
```

The cell shows a link to the Claude sign-in page. Sign in, approve access, copy the code the page shows and paste it into the cell. `create_token()` passes the code to Claude Code and returns the token without printing it.

It runs on Linux and macOS, Colab included. On Windows, run `claude setup-token` in a terminal instead.

## Check it

```python
from cosc651_core import check_token

print(check_token(token))
```

`check_token()` sends one short request signed in with the token and returns Claude's reply, which should be `ready`. A token that doesn't work raises `RuntimeError` with Claude Code's message.

## Save it

Open Secrets (the key icon on the left of Colab), add a secret named `CLAUDE_CODE_OAUTH_TOKEN` with the token as its value and turn on notebook access. The token signs in as you, so don't paste it anywhere else and clear any cell output that shows it.
