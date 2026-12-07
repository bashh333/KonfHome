#!/bin/sh
# Запуск транслятора: ./run.sh -o out.toml < input.conf
DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -x "$DIR/.venv/bin/python" ]; then
    PY="$DIR/.venv/bin/python"
else
    PY=python3
fi
PYTHONPATH="$DIR/src" exec "$PY" -m confgen "$@"
