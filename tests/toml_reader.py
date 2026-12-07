"""Чтение TOML в тестах: tomllib (Python 3.11+) или tomli."""

try:
    import tomllib as _toml
except ModuleNotFoundError:
    import tomli as _toml


def toml_loads(text):
    """Разбирает текст TOML в словарь."""
    return _toml.loads(text)
