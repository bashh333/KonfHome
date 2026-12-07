"""Узлы абстрактного синтаксического дерева учебного языка."""

from dataclasses import dataclass, field
from typing import List, Union


@dataclass(frozen=True)
class Number:
    """Целочисленный литерал."""

    value: int


@dataclass(frozen=True)
class String:
    """Строковый литерал вида @"текст"."""

    value: str


@dataclass(frozen=True)
class ConstRef:
    """Вычисление константы на этапе трансляции: ^{имя}."""

    name: str
    line: int
    column: int


@dataclass(frozen=True)
class Pair:
    """Пара «имя : значение» внутри словаря."""

    key: str
    value: "Node"
    line: int
    column: int


@dataclass(frozen=True)
class Dict:
    """Словарь вида $[ имя : значение, ... ]."""

    pairs: List[Pair] = field(default_factory=list)


@dataclass(frozen=True)
class LetDecl:
    """Объявление константы: let имя = значение;"""

    name: str
    value: "Node"
    line: int
    column: int


@dataclass(frozen=True)
class Program:
    """Вся программа: объявления констант и корневой словарь."""

    declarations: List[LetDecl]
    root: Dict


Node = Union[Number, String, ConstRef, Dict]
