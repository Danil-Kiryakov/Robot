"""Модуль с реализацией односвязного линейного списка.

Используется для хранения последовательности команд исполнителя «Робот».
"""
from __future__ import annotations
from typing import Iterator, Optional


class Node:
    """Узел односвязного списка.

    Attributes:
        value: данные узла (строка-команда).
        next: ссылка на следующий узел или None.
    """

    def __init__(self, value: str, next: Optional["Node"] = None) -> None:
        self.value: str = value
        self.next: Optional[Node] = next


class SinglyLinkedList:
    """Односвязный линейный список строк-команд."""

    def __init__(self) -> None:
        self.head: Optional[Node] = None
        self.tail: Optional[Node] = None
        self._size: int = 0

    def append(self, value: str) -> None:
        """Добавляет элемент в конец списка. O(1)."""
        new_node: Node = Node(value)
        if self.head is None:
            self.head = new_node
        else:
            assert self.tail is not None
            self.tail.next = new_node
        self.tail = new_node
        self._size += 1

    def clear(self) -> None:
        """Очищает список."""
        self.head = None
        self.tail = None
        self._size = 0

    def __len__(self) -> int:
        """Возвращает количество элементов."""
        return self._size

    def __iter__(self) -> Iterator[str]:
        """Итератор по элементам списка (обход по узлам)."""
        current: Optional[Node] = self.head
        while current is not None:
            yield current.value
            current = current.next

    def __str__(self) -> str:
        """Красивое представление для отладки."""
        return " -> ".join(str(item) for item in self) or "(пусто)"