import json
import os
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest
import yaml

from cosc651_core import resources


def test_public_resources_load_without_working_directory_assumptions(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)

    policy = resources.load_yaml("documents/date-policy.yaml")
    cases = resources.load_json("store/week-03-cases.json")
    refunds = resources.load_yaml("store/policies/refunds.yaml")

    assert policy["title"] == "Date handling"
    assert cases
    assert refunds["rules"]
    assert resources.read_text("store/api-url.txt").strip().startswith("https://")


def test_archived_policy_and_public_scoring_assets_remain_available():
    assert resources.load_yaml("store/policies/refunds-2025.yaml")
    assert resources.load_json("store/week-08-answers.json")


def test_data_file_provides_the_same_utf8_contents():
    name = "documents/date-policy.yaml"

    with resources.data_file(name) as path:
        assert isinstance(path, Path)
        assert path.is_file()
        assert path.read_text(encoding="utf-8") == resources.read_text(name)


@pytest.mark.parametrize(
    "name",
    [
        "",
        "/store/week-03-cases.json",
        "../pyproject.toml",
        "store/../documents/date-policy.yaml",
        "./store/api-url.txt",
        "store//api-url.txt",
        "store/",
        r"C:\course\policy.yaml",
        "C:/course/policy.yaml",
        r"store\api-url.txt",
        "store/\x00.json",
    ],
)
def test_resource_names_reject_absolute_paths_and_traversal(name):
    with pytest.raises(ValueError):
        resources.read_text(name)

    with pytest.raises(ValueError):
        with resources.data_file(name):
            pytest.fail("An invalid resource path was accepted.")


def test_resource_names_must_be_strings():
    with pytest.raises(TypeError, match="strings"):
        resources.read_text(Path("store/api-url.txt"))


def test_missing_files_raise_file_not_found():
    with pytest.raises(FileNotFoundError, match="Course resource not found"):
        resources.read_text("store/does-not-exist.json")

    with pytest.raises(FileNotFoundError, match="Course resource not found"):
        with resources.data_file("store/does-not-exist.json"):
            pytest.fail("A missing resource was accepted.")


def test_yaml_loading_rejects_python_object_constructors(monkeypatch):
    monkeypatch.setattr(
        resources,
        "read_text",
        lambda name: '!!python/object/apply:builtins.str ["unsafe"]',
    )

    with pytest.raises(yaml.constructor.ConstructorError):
        resources.load_yaml("unused.yaml")


def test_resources_work_from_a_zip_package(tmp_path):
    archive = tmp_path / "course-resources.zip"
    name = "documents/date-policy.yaml"
    expected_text = resources.read_text(name)
    expected_cases = resources.load_json("store/week-03-cases.json")

    with ZipFile(archive, "w") as bundle:
        bundle.writestr("cosc651_core/__init__.py", "")
        bundle.write(Path(resources.__file__), "cosc651_core/resources.py")
        bundle.writestr(f"cosc651_core/data/{name}", expected_text)
        bundle.writestr(
            "cosc651_core/data/store/week-03-cases.json",
            json.dumps(expected_cases),
        )

    program = """
import json
from pathlib import Path
import sys

sys.path.insert(0, sys.argv[1])
from cosc651_core.resources import data_file, load_json, load_yaml, read_text

name = "documents/date-policy.yaml"
assert load_yaml(name)["title"] == "Date handling"
assert load_json("store/week-03-cases.json")
with data_file(name) as path:
    assert isinstance(path, Path)
    assert path.is_file()
    assert path.read_text(encoding="utf-8") == read_text(name)
    extracted = path
assert not extracted.exists()
print(json.dumps({"text": read_text(name)}))
"""
    result = subprocess.run(
        [sys.executable, "-c", program, str(archive)],
        cwd=tmp_path,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        text=True,
        encoding="utf-8",
        capture_output=True,
        check=True,
    )

    assert json.loads(result.stdout)["text"] == expected_text
