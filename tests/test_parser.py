"""Тесты синтаксического разбора: каждая конструкция языка."""

import pytest

from confgen import nodes
from confgen.errors import ConfigSyntaxError
from confgen.parser import parse

ERROR_POSITION = (3, 3)


def root_value(text):
    """Разбирает $[ x : <text> ] и возвращает узел значения x."""
    (pair,) = parse("$[ x : " + text + " ]").root.pairs
    return pair.value


@pytest.mark.parametrize(
    "text, expected",
    [("0", 0), ("7", 7), ("1234567", 1234567), ("+42", 42),
     ("-42", -42), ("-0", 0), ("+0", 0)],
)
def test_numbers(text, expected):
    """Числа: [+-]?([1-9][0-9]*|0)."""
    assert root_value(text) == nodes.Number(expected)


@pytest.mark.parametrize("text", ["007", "01", "+-1", "--1", "1.5", "1e3"])
def test_bad_numbers(text):
    """Ведущие нули, двойные знаки и дроби запрещены."""
    with pytest.raises(ConfigSyntaxError):
        root_value(text)


@pytest.mark.parametrize(
    "text, expected",
    [('@"Это строка"', "Это строка"), ('@""', ""),
     ('@"a, b: $[ ^{c} ]"', "a, b: $[ ^{c} ]"),
     ('@"две\nстроки"', "две\nстроки")],
)
def test_strings(text, expected):
    """Строки: @"текст", внутри допускаются любые символы, кроме "."""
    assert root_value(text) == nodes.String(expected)


@pytest.mark.parametrize("text", ['"без собаки"', '@"не закрыта'])
def test_bad_strings(text):
    """Строка без @ или без закрывающей кавычки — ошибка."""
    with pytest.raises(ConfigSyntaxError):
        root_value(text)


def test_empty_dict():
    """Пустой словарь $[]."""
    assert parse("$[]").root == nodes.Dict([])


def test_dict_pairs_and_trailing_comma():
    """Пары разделяются запятыми, завершающая запятая допустима."""
    for text in ("$[ a : 1, b : 2 ]", "$[ a : 1, b : 2, ]"):
        keys = [p.key for p in parse(text).root.pairs]
        assert keys == ["a", "b"]


def test_nested_dicts():
    """Словари могут быть вложены на любую глубину."""
    program = parse("$[ a : $[ b : $[ c : @\"deep\" ] ] ]")
    (pair_a,) = program.root.pairs
    (pair_b,) = pair_a.value.pairs
    (pair_c,) = pair_b.value.pairs
    assert pair_c.value == nodes.String("deep")


@pytest.mark.parametrize(
    "text",
    ["$[ a : 1 b : 2 ]", "$[ a 1 ]", "$[ : 1 ]", "$[ a : ]",
     "$[ , ]", "$[ a : 1,, ]", "$[ a : 1", "[ a : 1 ]",
     "$[ Big : 1 ]", "$[ snake_case : 1 ]", "$[ a1 : 1 ]"],
)
def test_bad_dicts(text):
    """Нарушения синтаксиса словарей и имён."""
    with pytest.raises(ConfigSyntaxError):
        parse(text)


def test_let_declarations():
    """Объявления let имя = значение; перед корневым словарём."""
    program = parse("let a = 1; let b = @\"s\"; let c = $[]; $[]")
    names = [d.name for d in program.declarations]
    assert names == ["a", "b", "c"]
    *_, last = program.declarations
    assert last.value == nodes.Dict([])


@pytest.mark.parametrize(
    "text",
    ["let a = 1 $[]", "let a 1; $[]", "let = 1; $[]",
     "let A = 1; $[]", "let a = 1;", "$[] let a = 1;", ""],
)
def test_bad_let(text):
    """Пропуск ';', '=', имени или корневого словаря — ошибка."""
    with pytest.raises(ConfigSyntaxError):
        parse(text)


def test_const_ref():
    """Вычисление константы ^{имя} в словаре и в объявлении."""
    program = parse("let a = 1; let b = ^{a}; $[ x : ^{b} ]")
    _, second = program.declarations
    (pair,) = program.root.pairs
    assert second.value.name == "a"
    assert pair.value.name == "b"


@pytest.mark.parametrize("text", ["^{}", "^{a", "^a", "^{ A }", "{a}"])
def test_bad_const_ref(text):
    """Неполная или неверная ссылка на константу."""
    with pytest.raises(ConfigSyntaxError):
        root_value(text)


def test_comments_are_ignored():
    """Многострочные комментарии {{!-- ... --}} в любом месте."""
    text = (
        "{{!-- в начале\nвторая строка --}}\n"
        "let a = {{!-- внутри --}} 1;\n"
        "$[ x : 1, {{!-- между\nпарами --}} y : 2 ]\n"
        "{{!-- в конце --}}"
    )
    program = parse(text)
    assert [p.key for p in program.root.pairs] == ["x", "y"]


def test_unclosed_comment():
    """Незакрытый комментарий — ошибка."""
    with pytest.raises(ConfigSyntaxError):
        parse("{{!-- без конца\n$[]")


def test_error_position():
    """Сообщение содержит строку и столбец ошибки."""
    with pytest.raises(ConfigSyntaxError) as info:
        parse("$[\n  a : 1\n  b : 2\n]")
    assert (info.value.line, info.value.column) == ERROR_POSITION
    assert "строка 3, столбец 3" in str(info.value)
