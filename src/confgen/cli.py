"""Интерфейс командной строки транслятора."""

import argparse
import sys

from .errors import ConfigError
from .evaluator import evaluate
from .parser import parse
from .toml_writer import to_toml

EXIT_OK = 0
EXIT_TRANSLATION_ERROR = 1
EXIT_IO_ERROR = 2


def translate(text):
    """Переводит текст на учебном языке в текст TOML."""
    return to_toml(evaluate(parse(text)))


def build_arg_parser():
    """Создаёт разборщик аргументов командной строки."""
    arg_parser = argparse.ArgumentParser(
        prog="confgen",
        description=(
            "Читает учебный конфигурационный язык из stdin "
            "и записывает TOML в указанный файл."
        ),
    )
    arg_parser.add_argument(
        "-o",
        "--output",
        required=True,
        help="путь к выходному файлу TOML",
    )
    return arg_parser


def main(argv=None, stdin=None):
    """Точка входа: возвращает код завершения процесса."""
    args = build_arg_parser().parse_args(argv)
    source = stdin if stdin is not None else sys.stdin
    try:
        result = translate(source.read())
    except ConfigError as exc:
        print(exc, file=sys.stderr)
        return EXIT_TRANSLATION_ERROR
    try:
        with open(args.output, "w", encoding="utf-8") as out:
            out.write(result)
    except OSError as exc:
        print("Ошибка записи файла: {}".format(exc), file=sys.stderr)
        return EXIT_IO_ERROR
    return EXIT_OK
