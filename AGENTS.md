# COSC-651 Core

This repository owns the course-specific Python support package and selected
public lab data. The notebooks and unfinished student implementations remain in
the separate COSC-651-Labs repository.

- Keep imports under `cosc651_core` and Python sources under `src/`.
- Course-package installation instructions must use
  `python -m pip install --upgrade cosc-651-core`, without a version pin.
  Preserve release versions in package metadata and the changelog.
- Preserve the extracted adapter's behavior during packaging work.
- Read package data with `importlib.resources`; never assume the checkout exists.
- Keep public scoring data outside model requests. Keep private instructor
  material, student outputs, credentials, and notebook setup out of releases.
- Copy approved course data faithfully. Do not generate or rewrite course prose,
  prompts, policies, cases, or labels during packaging.
- Keep tests offline. Live Claude calls and changes to the labs need explicit
  authorization.
- Run pytest and Ruff, build the wheel and source archive, and check installation
  outside the checkout before publishing a release.
- Follow Craig's standing D: storage and cleanup instructions.
