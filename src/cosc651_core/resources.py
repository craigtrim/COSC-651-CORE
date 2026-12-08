"""Read the public course data included in this package."""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from importlib.resources import as_file, files
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import Any

import yaml


def _resource(name: str) -> Traversable:
    if not isinstance(name, str):
        raise TypeError("Resource names must be strings.")

    parts = name.split("/")
    if (
        not name
        or "\\" in name
        or ":" in name
        or "\x00" in name
        or any(part in {"", ".", ".."} for part in parts)
    ):
        raise ValueError("Use a relative POSIX resource name without traversal.")

    resource = files("cosc651_core").joinpath("data", *parts)
    if not resource.is_file():
        raise FileNotFoundError(f"Course resource not found: {name}")
    return resource


def read_text(name: str) -> str:
    """Read a public course resource as UTF-8 text."""
    return _resource(name).read_text(encoding="utf-8")


def load_json(name: str) -> Any:
    """Read and decode a public JSON resource."""
    return json.loads(read_text(name))


def load_yaml(name: str) -> Any:
    """Read a public YAML resource using safe loading."""
    return yaml.safe_load(read_text(name))


@contextmanager
def data_file(name: str) -> Iterator[Path]:
    """Provide a resource path that remains available inside the context."""
    with as_file(_resource(name)) as path:
        yield path
