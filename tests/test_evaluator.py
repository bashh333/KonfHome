"""Тесты вычисления констант на этапе трансляции."""

import pytest

from confgen.errors import ConfigSemanticError
from confgen.evaluator import evaluate
from confgen.parser import parse

UNDEFINED_LINE = 2


def run(text):
    """Разбирает и вычисляет программу."""
    return evaluate(parse(text))


def test_scalar_values():
    """Числа и строки переходят в int и str."""
    expected = {"n": -3, "s": "ok"}
    assert run('$[ n : -3, s : @"ok" ]') == expected


def test_constant_substitution():
    """Константы всех видов подставляются по имени."""
    text = (
        'let n = 5; let s = @"str"; let d = $[ k : 1 ];\n'
        "$[ a : ^{n}, b : ^{s}, c : ^{d} ]"
    )
    expected = {"a": 5, "b": "str", "c": {"k": 1}}
    assert run(text) == expected


def test_constant_uses_previous_constant():
    """Константа может ссылаться на объявленную ранее."""
    text = "let a = 1; let b = $[ inner : ^{a} ]; $[ x : ^{b} ]"
    expected = {"x": {"inner": 1}}
    assert run(text) == expected


def test_constant_inside_nested_dict():
    """Ссылка на константу на любой глубине вложенности."""
    text = "let a = 7; $[ x : $[ y : $[ z : ^{a} ] ] ]"
    expected = {"x": {"y": {"z": 7}}}
    assert run(text) == expected


def test_undefined_constant():
    """Неизвестная константа — ошибка с позицией."""
    with pytest.raises(ConfigSemanticError) as info:
        run("$[\n  a : ^{nope}\n]")
    assert info.value.line == UNDEFINED_LINE
    assert "nope" in str(info.value)


def test_forward_reference_is_error():
    """Константу нельзя использовать до объявления."""
    with pytest.raises(ConfigSemanticError):
        run("let a = ^{b}; let b = 1; $[]")


def test_self_reference_is_error():
    """Константа не видит сама себя."""
    with pytest.raises(ConfigSemanticError):
        run("let a = ^{a}; $[]")


def test_duplicate_constant():
    """Повторное объявление константы — ошибка."""
    with pytest.raises(ConfigSemanticError):
        run("let a = 1; let a = 2; $[]")


def test_duplicate_key():
    """Повтор ключа в одном словаре — ошибка."""
    with pytest.raises(ConfigSemanticError):
        run("$[ a : 1, a : 2 ]")


def test_same_key_in_different_dicts():
    """Одинаковые ключи в разных словарях допустимы."""
    expected = {"a": {"a": 1}}
    assert run("$[ a : $[ a : 1 ] ]") == expected


@pytest.mark.parametrize(
    "number, ok",
    [("9223372036854775807", True), ("-9223372036854775808", True),
     ("9223372036854775808", False), ("-9223372036854775809", False)],
)
def test_int64_range(number, ok):
    """Числа должны помещаться в 64-битное целое TOML."""
    text = "$[ n : " + number + " ]"
    if ok:
        assert run(text) == {"n": int(number)}
    else:
        with pytest.raises(ConfigSemanticError):
            run(text)
