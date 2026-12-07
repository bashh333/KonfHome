"""Тесты командной строки и примеров конфигураций."""

import io
import subprocess
import sys
from pathlib import Path

import pytest

from confgen.cli import EXIT_IO_ERROR, EXIT_OK, EXIT_TRANSLATION_ERROR, main

from .toml_reader import toml_loads

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = sorted((ROOT / "examples").glob("*.conf"))


def run_main(text, output):
    """Запускает main() с текстом на stdin."""
    return main(["-o", str(output)], stdin=io.StringIO(text))


def test_writes_toml_file(tmp_path):
    """Результат попадает в файл, заданный ключом -o."""
    out = tmp_path / "result.toml"
    assert run_main("let p = 80; $[ port : ^{p} ]", out) == EXIT_OK
    assert out.read_text(encoding="utf-8") == "port = 80\n"


def test_syntax_error_reported(tmp_path, capsys):
    """Синтаксическая ошибка печатается в stderr, файл не создаётся."""
    out = tmp_path / "result.toml"
    assert run_main("$[ a : ]", out) == EXIT_TRANSLATION_ERROR
    assert "Синтаксическая ошибка" in capsys.readouterr().err
    assert not out.exists()


def test_semantic_error_reported(tmp_path, capsys):
    """Семантическая ошибка печатается в stderr."""
    out = tmp_path / "result.toml"
    assert run_main("$[ a : ^{x} ]", out) == EXIT_TRANSLATION_ERROR
    assert "неизвестная константа" in capsys.readouterr().err


def test_unwritable_output(tmp_path, capsys):
    """Ошибка записи файла даёт отдельный код завершения."""
    out = tmp_path / "missing" / "result.toml"
    assert run_main("$[]", out) == EXIT_IO_ERROR
    assert "Ошибка записи" in capsys.readouterr().err


def test_output_key_required(capsys):
    """Без ключа -o программа завершается с ошибкой argparse."""
    with pytest.raises(SystemExit):
        main([], stdin=io.StringIO("$[]"))


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda p: p.stem)
def test_examples(example, tmp_path):
    """Каждый пример переводится в корректный TOML."""
    out = tmp_path / (example.stem + ".toml")
    text = example.read_text(encoding="utf-8")
    assert run_main(text, out) == EXIT_OK
    assert toml_loads(out.read_text(encoding="utf-8"))


def test_three_examples_exist():
    """В репозитории есть 3 примера из разных предметных областей."""
    assert len(EXAMPLES) == len(["webserver", "game", "smarthome"])


def test_module_entry_point(tmp_path):
    """Запуск как python -m confgen со stdin."""
    out = tmp_path / "result.toml"
    completed = subprocess.run(
        [sys.executable, "-m", "confgen", "-o", str(out)],
        input='$[ s : @"hi" ]',
        text=True,
        capture_output=True,
        cwd=str(ROOT / "src"),
        check=False,
    )
    assert completed.returncode == EXIT_OK, completed.stderr
    assert toml_loads(out.read_text(encoding="utf-8")) == {"s": "hi"}
