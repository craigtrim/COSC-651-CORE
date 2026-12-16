"""Shared support and public resources for the COSC-651 labs."""

# setup_token added in https://github.com/craigtrim/COSC-651-CORE/issues/1

from importlib.metadata import version

from .claude_pro import ClaudeProChat, course_chat_model
from .resources import data_file, load_json, load_yaml, read_text
from .setup_token import check_token, create_token

__version__ = version("cosc-651-core")

__all__ = [
    "ClaudeProChat",
    "__version__",
    "check_token",
    "course_chat_model",
    "create_token",
    "data_file",
    "load_json",
    "load_yaml",
    "read_text",
]
