"""Синтаксический разбор учебного языка с помощью Lark."""

from pathlib import Path

from lark import Lark, Transformer, v_args
from lark.exceptions import (
    UnexpectedCharacters,
    UnexpectedEOF,
    UnexpectedInput,
    UnexpectedToken,
    VisitError,
)

from . import nodes
from .errors import ConfigError, ConfigSyntaxError

GRAMMAR_PATH = Path(__file__).with_name("grammar.lark")

TOKEN_NAMES = {
    "NUMBER": "число",
    "STRING": "строка",
    "NAME": "имя",
    "LET": "'let'",
    "EQUAL": "'='",
    "SEMICOLON": "';'",
    "COLON": "':'",
    "COMMA": "','",
    "RSQB": "']'",
    "_DICT_OPEN": "'$['",
    "_REF_OPEN": "'^{'",
    "RBRACE": "'}'",
    "$END": "конец текста",
}

_LARK = Lark(
    GRAMMAR_PATH.read_text(encoding="utf-8"),
    parser="lalr",
    propagate_positions=True,
)


@v_args(inline=True)
class _AstBuilder(Transformer):
    """Превращает дерево разбора Lark в узлы модуля nodes."""

    def start(self, *items):
        """Отделяет объявления констант от корневого словаря."""
        *declarations, root = items
        return nodes.Program(list(declarations), root)

    def let_decl(self, name, value):
        """Строит объявление константы."""
        return nodes.LetDecl(str(name), value, name.line, name.column)

    def number(self, token):
        """Строит числовой литерал."""
        return nodes.Number(int(token))

    def string(self, token):
        """Строит строку, отбрасывая префикс @ и кавычки."""
        return nodes.String(str(token)[2:-1])

    def dict(self, *pairs):
        """Строит словарь из списка пар."""
        return nodes.Dict(list(pairs))

    def pair(self, name, value):
        """Строит пару «имя : значение»."""
        return nodes.Pair(str(name), value, name.line, name.column)

    def const_ref(self, name):
        """Строит ссылку на константу."""
        return nodes.ConstRef(str(name), name.line, name.column)


def _describe(names):
    """Переводит имена ожидаемых терминалов в понятный вид."""
    described = sorted({TOKEN_NAMES.get(n, n) for n in names})
    return ", ".join(described)


def _end_position(text):
    """Возвращает (строка, столбец) позиции сразу за концом текста."""
    lines = text.split("\n")
    return len(lines), len(lines[-1]) + 1


def _expected(exc):
    """Возвращает действительно допустимые лексемы для UnexpectedToken."""
    return getattr(exc, "accepts", None) or exc.expected


def _syntax_error(exc, text):
    """Формирует ConfigSyntaxError из исключения Lark."""
    is_eof = isinstance(exc, UnexpectedEOF) or (
        isinstance(exc, UnexpectedToken) and exc.token.type == "$END"
    )
    if is_eof:
        line, column = _end_position(text)
        message = "неожиданный конец текста; ожидалось: {}".format(
            _describe(_expected(exc))
        )
        return ConfigSyntaxError(message, line, column)
    if isinstance(exc, UnexpectedCharacters):
        message = "недопустимый символ {!r}".format(exc.char)
    else:
        message = "неожиданная лексема {!r}; ожидалось: {}".format(
            str(exc.token), _describe(_expected(exc))
        )
    context = exc.get_context(text).rstrip("\n")
    return ConfigSyntaxError(
        message + "\n" + context, exc.line, exc.column
    )


def parse(text):
    """Разбирает текст программы и возвращает nodes.Program.

    Синтаксические ошибки приводятся к ConfigSyntaxError.
    """
    try:
        tree = _LARK.parse(text)
    except UnexpectedInput as exc:
        raise _syntax_error(exc, text) from None
    try:
        return _AstBuilder().transform(tree)
    except VisitError as exc:
        if isinstance(exc.orig_exc, ConfigError):
            raise exc.orig_exc from None
        raise
