# COSC-651 Core

`cosc-651-core` provides the Claude Pro adapter and public JSON/YAML files used
in COSC-651, Agentic AI at Maryville University. Install it to access that shared
code and data without downloading individual files into your working directory.

The notebooks and student work live in
[COSC-651-Labs](https://github.com/craigtrim/COSC-651-Labs). This documentation
describes package version **0.1.0**.

## Install

Use Python 3.11 or later in your Python environment:

```bash
python -m pip install cosc-651-core==0.1.0
```

The distribution name is `cosc-651-core`. Import it as `cosc651_core`.

## Read a bundled policy

```python
from cosc651_core import load_yaml

policy = load_yaml("documents/date-policy.yaml")

print(policy["status"])
```

Resource names are relative to the package's data directory. You can run this
code from any working directory. See [Course data](data.md) for the resource
functions and available files.

## Use Claude through LangChain

The adapter requires Claude Code to be installed and authenticated with your own
Claude account. After completing that setup:

```python
from cosc651_core import course_chat_model

model = course_chat_model()
reply = model.invoke("Welcome a new COSC-651 student in one sentence.")

print(reply.text)
```

`model.invoke(...)` sends a model request. Installing or importing the package
makes no model requests. Read [Claude Pro adapter](claude-pro.md) for
authentication, model selection, and tool use.

## Package versions

Pin the package version used by your lab. Each release keeps its adapter and
bundled data together. The
[changelog](https://github.com/craigtrim/cosc-651-core/blob/master/CHANGELOG.md)
records package changes; the
[PyPI project](https://pypi.org/project/cosc-651-core/) lists published versions.
