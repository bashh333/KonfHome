"""Вычисление констант на этапе трансляции и проверка семантики."""

from . import nodes
from .errors import ConfigSemanticError

INT64_MIN = -(2 ** 63)
INT64_MAX = 2 ** 63 - 1


class Evaluator:
    """Вычисляет программу в обычные значения Python.

    Числа превращаются в int, строки — в str, словари — в dict.
    Константы видны только после своего объявления.
    """

    def __init__(self):
        """Создаёт пустую таблицу констант."""
        self.constants = {}

    def run(self, program):
        """Объявляет константы по порядку и вычисляет корневой словарь."""
        for decl in program.declarations:
            self.declare(decl)
        return self.evaluate(program.root)

    def declare(self, decl):
        """Добавляет константу; повторное объявление — ошибка."""
        if decl.name in self.constants:
            raise ConfigSemanticError(
                "константа '{}' уже объявлена".format(decl.name),
                decl.line,
                decl.column,
            )
        self.constants[decl.name] = self.evaluate(decl.value)

    def evaluate(self, node):
        """Вычисляет значение произвольного узла."""
        if isinstance(node, nodes.Number):
            return self._number(node)
        if isinstance(node, nodes.String):
            return node.value
        if isinstance(node, nodes.ConstRef):
            return self._const_ref(node)
        if isinstance(node, nodes.Dict):
            return self._dict(node)
        raise TypeError("неизвестный узел: {!r}".format(node))

    @staticmethod
    def _number(node):
        """Проверяет, что число помещается в 64-битное целое TOML."""
        if not INT64_MIN <= node.value <= INT64_MAX:
            raise ConfigSemanticError(
                "число {} не помещается в 64 бита".format(node.value)
            )
        return node.value

    def _const_ref(self, node):
        """Подставляет значение ранее объявленной константы."""
        if node.name not in self.constants:
            raise ConfigSemanticError(
                "неизвестная константа '{}'".format(node.name),
                node.line,
                node.column,
            )
        return self.constants[node.name]

    def _dict(self, node):
        """Вычисляет словарь; повтор ключа — ошибка."""
        result = {}
        for pair in node.pairs:
            if pair.key in result:
                raise ConfigSemanticError(
                    "ключ '{}' повторяется в словаре".format(pair.key),
                    pair.line,
                    pair.column,
                )
            result[pair.key] = self.evaluate(pair.value)
        return result


def evaluate(program):
    """Вычисляет программу и возвращает корневой словарь."""
    return Evaluator().run(program)
