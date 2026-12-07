"""Исключения транслятора."""


class ConfigError(Exception):
    """Базовая ошибка трансляции с позицией в исходном тексте."""

    kind = "Ошибка"

    def __init__(self, message, line=None, column=None):
        """Сохраняет сообщение и (необязательно) позицию ошибки."""
        self.message = message
        self.line = line
        self.column = column
        super().__init__(self.__str__())

    def __str__(self):
        """Возвращает сообщение вида «Вид ошибки (строка N, столбец M): …»."""
        if self.line is None:
            return "{}: {}".format(self.kind, self.message)
        return "{} (строка {}, столбец {}): {}".format(
            self.kind, self.line, self.column, self.message
        )


class ConfigSyntaxError(ConfigError):
    """Синтаксическая ошибка во входном тексте."""

    kind = "Синтаксическая ошибка"


class ConfigSemanticError(ConfigError):
    """Смысловая ошибка: неизвестная константа, повтор ключа и т. п."""

    kind = "Семантическая ошибка"
