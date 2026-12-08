# Public course data

Read the packaged policies and cases by resource name. The functions work from
any working directory, including when the package is installed without a copy of
the source repository.

```python
from cosc651_core import load_json, load_yaml, read_text

date_policy = load_yaml("documents/date-policy.yaml")
cases = load_json("store/week-03-cases.json")
store_url = read_text("store/api-url.txt").strip()
```

Names are relative to the package's data directory. Use forward slashes and omit
the `data/` prefix.

## Read a file

### `read_text(name: str) -> str`

Returns the file's contents decoded as UTF-8. Call `.strip()` when you need to
remove leading or trailing whitespace, as in the URL example.

### `load_json(name: str) -> Any`

Reads the file as UTF-8 and returns the Python value produced by
`json.loads`, such as a dictionary or list. Invalid JSON raises
`json.JSONDecodeError`.

### `load_yaml(name: str) -> Any`

Reads the file as UTF-8 and returns the Python value produced by
`yaml.safe_load`. This uses YAML's safe loader, which rejects Python object
constructors. Invalid or unsupported YAML raises `yaml.YAMLError`.

## Use a filesystem path

### `data_file(name: str) -> Iterator[Path]`

This function is decorated with `contextlib.contextmanager`. Use a `with`
block to obtain a `pathlib.Path` for code that needs a filename.

```python
from cosc651_core import data_file

with data_file("store/policies/refunds.yaml") as policy_path:
    policy_text = policy_path.read_text(encoding="utf-8")
```

Use the path inside the block. A zipped installation may require a temporary
file, which is removed when the block closes. The text read from that path
remains available afterward.

## Resource names and errors

All four functions accept the same relative POSIX resource names, such as
`documents/date-policy.yaml` or `store/policies/refunds.yaml`.

| Error | Cause |
| --- | --- |
| `TypeError` | The name is not a string. |
| `ValueError` | The name is empty, absolute, or contains `.` or `..` path components, empty components, backslashes, colons, or a NUL character. |
| `FileNotFoundError` | The name does not identify a packaged file, including when it identifies a directory. |
| `UnicodeDecodeError` | A text-reading function cannot decode the contents as UTF-8. |

Repeated or trailing slashes create empty path components and are rejected.
For `data_file`, name validation and file lookup happen when you enter the
`with` block.

## Included files

The package contains 27 public data files. Public expected answers are supplied
for scoring and analysis. Keep those answers outside model requests.

### Shared resources

- `documents/date-policy.yaml`
- `store/api-url.txt`
- `store/reply-rules.yaml`

### Store policies

These nine files are under `store/policies/`. The archived refund policy remains
available as a fixture.

```text
accessibility.yaml
billing.yaml
delivery.yaml
exchanges.yaml
refunds.yaml
refunds-2025.yaml
resale.yaml
transfers.yaml
weather.yaml
```

### Weekly JSON resources

These 15 files are under `store/`.

| Week | Files |
| --- | --- |
| 2 | `week-02-questions.json`, `week-02-answers.json` |
| 3 | `week-03-cases.json`, `week-03-facts.json` |
| 4 | `week-04-cases.json`, `week-04-answers.json` |
| 5 | `week-05-cases.json`, `week-05-answers.json` |
| 6 | `week-06-cases.json`, `week-06-answers.json`, `week-06-replies.json` |
| 7 | `week-07-cases.json`, `week-07-answers.json` |
| 8 | `week-08-cases.json`, `week-08-answers.json` |
