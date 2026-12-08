"""Shared support and public resources for the COSC-651 labs."""

from importlib.metadata import version

from .claude_pro import ClaudeProChat, course_chat_model
from .resources import data_file, load_json, load_yaml, read_text

__version__ = version("cosc-651-core")

__all__ = [
    "ClaudeProChat",
    "__version__",
    "course_chat_model",
    "data_file",
    "load_json",
    "load_yaml",
    "read_text",
]
