"""Тесты вывода в формат TOML."""

import pytest

from confgen.toml_writer import format_string, to_toml

from .toml_reader import toml_loads


def test_scalars():
    """Пары верхнего уровня записываются как ключ = значение."""
    config = {"a": 1, "b": "x"}
    assert to_toml(config) == 'a = 1\nb = "x"\n'


def test_empty_config():
    """Пустой корневой словарь даёт пустой файл."""
    assert to_toml({}) == ""


def test_nested_tables():
    """Вложенные словари становятся таблицами [a.b]."""
    config = {"top": 1, "a": {"x": 2, "b": {"y": 3}}, "c": {}}
    expected = (
        "top = 1\n\n"
        "[a]\nx = 2\n\n"
        "[a.b]\ny = 3\n\n"
        "[c]\n"
    )
    assert to_toml(config) == expected


def test_intermediate_table_header_skipped():
    """Таблица только из подтаблиц не получает собственного заголовка."""
    config = {"a": {"b": {"c": 1}}}
    assert to_toml(config) == "[a.b]\nc = 1\n"
    assert toml_loads(to_toml(config)) == config


def test_scalars_go_before_tables():
    """Скаляры таблицы пишутся до вложенных таблиц."""
    config = {"sub": {"k": 1}, "after": 2}
    assert toml_loads(to_toml(config)) == config


@pytest.mark.parametrize(
    "value, expected",
    [("plain", '"plain"'), ("a\\b", '"a\\\\b"'), ("q\"q", '"q\\"q"'),
     ("a\nb", '"a\\nb"'), ("tab\t", '"tab\\t"'), ("\x01", '"\\u0001"'),
     ("юникод", '"юникод"')],
)
def test_string_escaping(value, expected):
    """Спецсимволы экранируются по правилам TOML."""
    assert format_string(value) == expected


def test_round_trip():
    """Результат читается стандартным разборщиком TOML без потерь."""
    config = {
        "s": "path\\to\nfile",
        "n": -9223372036854775808,
        "d": {"e": {}, "f": {"g": "h"}},
    }
    assert toml_loads(to_toml(config)) == config


def test_unsupported_value():
    """Значения вне языка (например, bool) не сериализуются."""
    with pytest.raises(TypeError):
        to_toml({"flag": True})
