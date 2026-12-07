# confgen — транслятор учебного конфигурационного языка в TOML

Домашняя работа по дисциплине «Конфигурационное управление», **вариант 22**.

## 1. Общее описание

`confgen` — инструмент командной строки, который читает текст на учебном
конфигурационном языке из **стандартного ввода**, проверяет его, вычисляет
константы и записывает результат в формате **TOML** в файл, путь к которому
задан ключом `-o` / `--output`. Синтаксические и смысловые ошибки выводятся
в stderr с номером строки и столбца.

Реализация: Python 3.9+, синтаксический разбор — генератор парсеров
[Lark](https://github.com/lark-parser/lark) (LALR(1)), грамматика описана
в файле [`src/confgen/grammar.lark`](src/confgen/grammar.lark).

### Синтаксис языка

| Конструкция | Синтаксис | Пример |
|---|---|---|
| Многострочный комментарий | `{{!-- ... --}}` | `{{!-- текст --}}` |
| Число | `[+-]?([1-9][0-9]*\|0)` | `42`, `-7`, `+0` |
| Строка | `@"текст"` | `@"Это строка"` |
| Имя | `[a-z]+` | `port` |
| Словарь | `$[ имя : значение, ... ]` | `$[ a : 1, b : @"x" ]` |
| Объявление константы | `let имя = значение;` | `let port = 80;` |
| Вычисление константы | `^{имя}` | `^{port}` |

Значения — числа, строки, словари и вычисляемые константы. Словари могут быть
вложены на любую глубину, константа может хранить любое значение (в том числе
словарь) и ссылаться на объявленные ранее константы.

Программа состоит из нуля или более объявлений `let`, за которыми следует
**корневой словарь** — он становится документом TOML.

Грамматика (Lark EBNF):

```
start: let_decl* dict
let_decl: "let" NAME "=" value ";"
?value: NUMBER -> number | STRING -> string | dict | const_ref
dict: "$[" (pair ("," pair)* ","?)? "]"
pair: NAME ":" value
const_ref: "^{" NAME "}"
NUMBER: /[+-]?([1-9][0-9]*|0)(?![0-9])/
STRING: /@"[^"]*"/
NAME: /[a-z]+/
COMMENT: /\{\{!--.*?--\}\}/s      (игнорируется, как и пробелы)
```

### Правила трансляции в TOML

* число → целое TOML (знак `+` опускается: `+25` → `25`);
* строка → базовая строка TOML, спецсимволы (`\`, перевод строки,
  табуляция, управляющие символы) экранируются;
* словарь верхнего уровня → пары `ключ = значение` документа;
* вложенный словарь → таблица `[путь.ключ]`; таблица, состоящая только
  из подтаблиц, объявляется неявно и отдельного заголовка не получает;
* `^{имя}` заменяется значением константы на этапе трансляции,
  в TOML константы не попадают.

### Обнаруживаемые ошибки

| Вид | Пример входа | Сообщение |
|---|---|---|
| Синтаксическая | `$[ a : 1 b : 2 ]` | `Синтаксическая ошибка (строка 1, столбец 10): неожиданная лексема 'b'; ожидалось: ',', ']'` |
| Синтаксическая | `$[ a : 007 ]` | `Синтаксическая ошибка (строка 1, столбец 8): недопустимый символ '0'` |
| Синтаксическая | `let x = 1;` | `Синтаксическая ошибка (строка 1, столбец 11): неожиданный конец текста; ожидалось: '$[', 'let'` |
| Семантическая | `$[ a : ^{x} ]` | `Семантическая ошибка (строка 1, столбец 10): неизвестная константа 'x'` |
| Семантическая | `let a = 1; let a = 2; $[]` | `... константа 'a' уже объявлена` |
| Семантическая | `$[ a : 1, a : 2 ]` | `... ключ 'a' повторяется в словаре` |
| Семантическая | `$[ n : 9223372036854775808 ]` | `... число ... не помещается в 64 бита` |

Для синтаксических ошибок дополнительно печатается фрагмент строки
с указателем `^` на место ошибки.

## 2. Функции и настройки

### Командная строка

```
./run.sh -o ФАЙЛ < вход.conf
python -m confgen -o ФАЙЛ < вход.conf     # из каталога src
```

| Ключ | Описание |
|---|---|
| `-o`, `--output` | путь к выходному файлу TOML (обязательный) |
| `-h`, `--help` | справка |

Коды завершения: `0` — успех, `1` — ошибка трансляции (синтаксис/семантика),
`2` — ошибка записи выходного файла. При ошибке трансляции выходной файл
не создаётся.

### Модули и функции (`src/confgen`)

| Модуль | Функция / класс | Назначение |
|---|---|---|
| `grammar.lark` | — | грамматика языка для Lark |
| `parser.py` | `parse(text)` | разбор текста, возвращает `ast.Program`; ошибки Lark переводятся в `ConfigSyntaxError` с позицией |
| `parser.py` | `_AstBuilder` | `lark.Transformer`, строит узлы AST из дерева разбора |
| `ast.py` | `Number`, `String`, `Dict`, `Pair`, `ConstRef`, `LetDecl`, `Program` | узлы синтаксического дерева |
| `evaluator.py` | `evaluate(program)`, `Evaluator` | вычисление констант, проверка повторов и диапазона чисел |
| `toml_writer.py` | `to_toml(config)` | сериализация словаря в TOML |
| `toml_writer.py` | `format_string(value)`, `format_scalar(value)` | запись строк (с экранированием) и чисел |
| `errors.py` | `ConfigError`, `ConfigSyntaxError`, `ConfigSemanticError` | ошибки с номером строки и столбца |
| `cli.py` | `translate(text)` | полный конвейер: текст → TOML |
| `cli.py` | `main(argv, stdin)` | точка входа командной строки |

## 3. Сборка и запуск тестов

Требуется Python 3.9 или новее.

```bash
make install        # создать .venv и установить зависимости
make test           # запустить тесты (pytest)
make examples       # перевести все примеры из examples/ в TOML
```

Без `make`:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -v
```

Тесты (`tests/`) покрывают все конструкции языка и их вложенность:
числа (включая знаки и недопустимые ведущие нули), строки, пустые,
многоэлементные и вложенные словари, завершающую запятую, имена,
объявления и вычисление констант (в том числе константа-словарь и ссылки
на глубине), комментарии в разных местах, все виды ошибок с позициями,
экранирование строк и корректность TOML (результат читается стандартным
`tomllib`/`tomli`), работу командной строки и три примера.

## 4. Примеры использования

```bash
echo 'let p = 80; $[ port : ^{p}, name : @"web" ]' | ./run.sh -o out.toml
cat out.toml
```

```toml
port = 80
name = "web"
```

### Пример 1. Веб-сервер

```bash
./run.sh -o webserver.toml < examples/webserver.conf
```

Вход `examples/webserver.conf`:

```
{{!--
Пример 1. Веб-сервер с балансировкой нагрузки.
Общие значения вынесены в константы.
--}}
let port = 8080;
let timeout = 30;
let backend = $[
  timeout : ^{timeout},
  retries : 3,
];

$[
  name : @"shop-frontend",
  port : ^{port},
  tls : $[
    cert : @"/etc/ssl/shop.crt",
    key : @"/etc/ssl/shop.key",
  ],
  upstream : $[
    primary : $[ host : @"10.0.0.11", settings : ^{backend} ],
    reserve : $[ host : @"10.0.0.12", settings : ^{backend} ],
  ],
  logging : $[ level : @"info", rotate : 7 ],
]
```

Результат `webserver.toml`:

```toml
name = "shop-frontend"
port = 8080

[tls]
cert = "/etc/ssl/shop.crt"
key = "/etc/ssl/shop.key"

[upstream.primary]
host = "10.0.0.11"

[upstream.primary.settings]
timeout = 30
retries = 3

[upstream.reserve]
host = "10.0.0.12"

[upstream.reserve.settings]
timeout = 30
retries = 3

[logging]
level = "info"
rotate = 7
```

### Пример 2. Настройки игры

```bash
./run.sh -o game.toml < examples/game.conf
```

Вход `examples/game.conf`:

```
{{!--
Пример 2. Настройки компьютерной игры:
параметры персонажа, уровни сложности и управление.
--}}
let hp = 100;
let speed = 5;
let hero = $[ health : ^{hp}, speed : ^{speed}, mana : 40 ];

$[
  title : @"Dungeon Runner",
  version : 3,
  player : ^{hero},
  difficulty : $[
    easy : $[ damage : -10, lives : 5 ],
    hard : $[ damage : +25, lives : 1 ],
  ],
  controls : $[
    jump : @"Space",
    attack : @"LeftMouse",
  ],
]
```

Результат `game.toml`:

```toml
title = "Dungeon Runner"
version = 3

[player]
health = 100
speed = 5
mana = 40

[difficulty.easy]
damage = -10
lives = 5

[difficulty.hard]
damage = 25
lives = 1

[controls]
jump = "Space"
attack = "LeftMouse"
```

### Пример 3. Умный дом

```bash
./run.sh -o smarthome.toml < examples/smarthome.conf
```

Вход `examples/smarthome.conf`:

```
{{!--
Пример 3. Умный дом: датчики, термостат и сценарии.
--}}
let comfort = 22;
let night = 18;
let hub = @"mqtt://192.168.1.5:1883";

$[
  hub : ^{hub},
  thermostat : $[
    day : ^{comfort},
    night : ^{night},
    outside : -15,
  ],
  sensors : $[
    kitchen : $[ type : @"smoke", interval : 10 ],
    hall : $[ type : @"motion", interval : 1 ],
  ],
  scenes : $[
    away : $[ temperature : ^{night}, lights : @"off" ],
    party : $[ temperature : ^{comfort}, lights : @"rgb" ],
  ],
]
```

Результат `smarthome.toml`:

```toml
hub = "mqtt://192.168.1.5:1883"

[thermostat]
day = 22
night = 18
outside = -15

[sensors.kitchen]
type = "smoke"
interval = 10

[sensors.hall]
type = "motion"
interval = 1

[scenes.away]
temperature = 18
lights = "off"

[scenes.party]
temperature = 22
lights = "rgb"
```

Структура репозитория:

```
src/confgen/      исходный код транслятора
tests/            тесты pytest
examples/         три примера конфигураций
run.sh            запуск транслятора
Makefile          установка, тесты, примеры
```
