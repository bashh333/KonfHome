"""Сериализация вычисленной конфигурации в формат TOML."""

_ESCAPES = {
    "\\": "\\\\",
    '"': '\\"',
    "\b": "\\b",
    "\t": "\\t",
    "\n": "\\n",
    "\f": "\\f",
    "\r": "\\r",
}

FIRST_PRINTABLE = 0x20
DELETE_CHAR = 0x7F


def format_string(value):
    """Записывает строку как базовую строку TOML с экранированием."""
    parts = []
    for char in value:
        code = ord(char)
        if char in _ESCAPES:
            parts.append(_ESCAPES[char])
        elif code < FIRST_PRINTABLE or code == DELETE_CHAR:
            parts.append("\\u{:04X}".format(code))
        else:
            parts.append(char)
    return '"' + "".join(parts) + '"'


def format_scalar(value):
    """Записывает число или строку в синтаксисе TOML."""
    if isinstance(value, bool):
        raise TypeError("логические значения не поддерживаются")
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return format_string(value)
    raise TypeError("неподдерживаемое значение: {!r}".format(value))


def _needs_header(table):
    """Заголовок нужен таблице со скалярами или пустой таблице.

    Таблица только из вложенных таблиц объявляется в TOML неявно.
    """
    return not table or any(not isinstance(v, dict) for v in table.values())


def _write_table(lines, path, table):
    """Пишет пары таблицы, затем вложенные таблицы как [путь.ключ]."""
    if path and _needs_header(table):
        lines.append("")
        lines.append("[{}]".format(".".join(path)))
    for key, value in table.items():
        if not isinstance(value, dict):
            lines.append("{} = {}".format(key, format_scalar(value)))
    for key, value in table.items():
        if isinstance(value, dict):
            _write_table(lines, path + [key], value)


def to_toml(config):
    """Возвращает текст TOML для корневого словаря config."""
    lines = []
    _write_table(lines, [], config)
    text = "\n".join(lines).strip("\n")
    return text + "\n" if text else ""
