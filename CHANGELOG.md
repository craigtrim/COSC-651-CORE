# Changelog

## 0.2.0

- Add `create_token()`, which runs `claude setup-token` from a notebook cell and returns the token, for students who can't run a terminal ([#1](https://github.com/craigtrim/COSC-651-CORE/issues/1)).
- Add `check_token()`, which sends one short request signed in with a token.
- `_run_claude` takes an optional keyword-only `token`; the adapter's calls are unchanged.

## 0.1.0

- Extract the existing Claude Pro adapter into `cosc651_core.claude_pro`.
- Bundle the public lab JSON/YAML files and store endpoint configuration.
- Add working-directory-independent resource access through `importlib.resources`.
- Provide offline adapter and resource tests, package metadata, and CI checks.
