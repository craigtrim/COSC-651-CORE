# Development

Clone the [repository](https://github.com/craigtrim/COSC-651-CORE) and activate a
Python 3.11 or later virtual environment. Install the package and development
tools from the checkout:

```bash
python -m pip install -e ".[dev]"
```

## Check a change

```bash
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

The tests exercise the adapter and resource loaders offline. They do not send
Claude requests or establish that a notebook has run successfully in Colab.

CI checks Python 3.11 and 3.13 with current dependencies, plus Python 3.11 with
the minimum declared runtime dependencies. It also builds the distributions,
checks their metadata, and installs the wheel outside the checkout.

## Work on the documentation

The documentation sources are Markdown files in `docs/`. MkDocs converts them
to the hosted site:

```bash
python -m pip install -r requirements/docs.txt
python -m mkdocs serve
```

Open the local URL printed by MkDocs. To check the full build:

```bash
python -m mkdocs build --strict
```

The Documentation workflow checks pull requests that change the docs or their
build configuration. Those changes deploy to GitHub Pages after they reach
`master`. The workflow can also be run manually from GitHub Actions.

## Build a package

```bash
python -m build
python -m twine check --strict dist/*
```

Before publishing, install the built wheel in a separate environment outside the
checkout and verify its imports and bundled resources. Preserve the adapter's
behavior when making packaging changes. Public resource files should match
their approved lab sources.

Keep notebook setup and unfinished student implementations in the separate
Labs repository. Instructor records and reserved evaluation data do not belong
in this package.
