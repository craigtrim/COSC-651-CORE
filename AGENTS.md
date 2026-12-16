# COSC-651 Core

This repository owns the course-specific Python support package and selected
public lab data. The notebooks and unfinished student implementations remain in
the separate COSC-651-Labs repository.

## Local repository relationships

Craig's checkout is `D:\git\cosc\651\content\core`, origin `https://github.com/craigtrim/COSC-651-CORE.git` (public). Read the parent workspace and course `AGENTS.md` files. The neighboring checkouts are `../labs` for student notebooks and public runtime data, and `../master` for authored course pages and private instructor evidence. The private term record is `../../terms/2027-sp2`.

Bundled store resources live in `src/cosc651_core/data/store/` and match the approved public files in `../labs/data/store/`. Keep intended data changes consistent across those owners. Develop core in its own environment; the master/labs shared environment does not supply this package. These local paths locate source repositories; installed package data must remain independent of their locations.

## Package and release rules

- Keep imports under `cosc651_core` and Python sources under `src/`.
- Course-package installation instructions must use
  `python -m pip install --upgrade cosc-651-core`, without a version pin.
  Preserve release versions in package metadata and the changelog.
- Preserve the extracted adapter's behavior during packaging work.
- Read package data with `importlib.resources`; never assume the checkout exists.
- Keep public scoring data outside model requests. Keep private instructor
  material, student outputs, credentials, and notebook setup out of releases.
- `setup_token.py` is the one exception, at Craig's direction (https://github.com/craigtrim/COSC-651-CORE/issues/1): it runs Claude Code's own `claude setup-token` for students without a terminal and returns the token to the caller without printing or storing it.
- Copy approved course data faithfully. Do not generate or rewrite course prose,
  prompts, policies, cases, or labels during packaging.
- Keep tests offline. Live Claude calls and changes to the labs need explicit
  authorization.
- Run pytest and Ruff, build the wheel and source archive, and check installation
  outside the checkout before publishing a release.
- Follow Craig's standing D: storage and cleanup instructions.
