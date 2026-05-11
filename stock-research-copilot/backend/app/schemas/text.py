from typing import Any


def strip_required_text(value: Any) -> Any:
    if value is None or not isinstance(value, str):
        return value
    return value.strip()


def strip_optional_text(value: Any) -> Any:
    if value is None or not isinstance(value, str):
        return value
    stripped_value = value.strip()
    return stripped_value or None
