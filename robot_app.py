"""Учебный исполнитель «Робот» с графическим интерфейсом.

Поле 8x8, 5 команд: ВВЕРХ, ВНИЗ, ВПРАВО, ВЛЕВО, ЗАКРАСЬ.
Команды хранятся в односвязном линейном списке (см. linked_list.py).
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from linked_list import SinglyLinkedList, Node

# Константы ---------------------------------------------------------------
GRID_SIZE: int = 8
CELL_SIZE: int = 50
VALID_COMMANDS: tuple[str, ...] = ("ВВЕРХ", "ВНИЗ", "ВПРАВО", "ВЛЕВО", "ЗАКРАСЬ")
DELTA: dict[str, tuple[int, int]] = {  # смещение (row, col)
    "ВВЕРХ": (-1, 0),
    "ВНИЗ": (1, 0),
    "ВПРАВО": (0, 1),
    "ВЛЕВО": (0, -1),
}


class RobotError(Exception):
    """Базовое исключение робота."""


class InvalidCommandError(RobotError):
    """Неизвестная команда в тексте программы."""

    def __init__(self, line_number: int, token: str) -> None:
        super().__init__(
            f"Строка {line_number}: неизвестная команда '{token}'. "
            f"Допустимые: {', '.join(VALID_COMMANDS)}"
        )
        self.line_number = line_number
        self.token = token


class WallCollisionError(RobotError):
    """Робот упёрся в стену."""

    def __init__(self, command: str) -> None:
        super().__init__(f"Ошибка! Робот упёрся в стену при выполнении команды «{command}»")
        self.command = command


class Robot:
    """Логика исполнителя: позиция на поле и закрашенные клетки."""

    def __init__(self, size: int = GRID_SIZE) -> None:
        self.size: int = size
        self.row: int = 0
        self.col: int = 0
        self.painted: set[tuple[int, int]] = set()

    def move(self, command: str) -> None:
        """Смещает робота; бросает WallCollisionError при упоре в стену."""
        dr, dc = DELTA[command]
        new_row, new_col = self.row + dr, self.col + dc
        if not (0 <= new_row < self.size and 0 <= new_col < self.size):
            raise WallCollisionError(command)
        self.row, self.col = new_row, new_col

    def paint(self) -> None:
        """Закрашивает текущую клетку."""
        self.painted.add((self.row, self.col))

    def reset(self, row: int = 0, col: int = 0) -> None:
        """Сброс состояния робота."""
        self.row, self.col = row, col
        self.painted.clear()


class RobotApp:
    """Главное окно приложения."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Исполнитель «Робот»")
        self.root.resizable(False, False)

        self.robot: Robot = Robot()
        self.commands: SinglyLinkedList = SinglyLinkedList()
        self._iter: object | None = None
        self.running: bool = False
        self.cell_ids: list[list[int]] = []
        self.robot_id: int = 0

        self._build_menu()
        self._build_ui()
        self._draw_field()
        self._draw_robot()

    # ---------- Меню (п.3 задания: исходное положение через меню) ----------
    def _build_menu(self) -> None:
        """Создаёт меню «Робот» с пунктом установки позиции."""
        menu = tk.Menu(self.root)
        self.root.config(menu=menu)
        robot_menu = tk.Menu(menu, tearoff=0)
        menu.add_cascade(label="Робот", menu=robot_menu)
        robot_menu.add_command(label="Установить робота...", command=self.ask_position)
        robot_menu.add_separator()
        robot_menu.add_command(label="Выход", command=self.root.destroy)

    def ask_position(self) -> None:
        """Диалог выбора клетки (1..8) с защитой от некорректного ввода."""
        if self.running:
            messagebox.showwarning("Нельзя", "Дождитесь окончания выполнения программы.")
            return
        try:
            row = simpledialog.askinteger(
                "Строка робота", f"Номер строки (1-{GRID_SIZE}):",
                minvalue=1, maxvalue=GRID_SIZE, parent=self.root)
            if row is None:
                return
            col = simpledialog.askinteger(
                "Столбец робота", f"Номер столбца (1-{GRID_SIZE}):",
                minvalue=1, maxvalue=GRID_SIZE, parent=self.root)
            if col is None:
                return
            self.robot.reset(row - 1, col - 1)
            self._redraw_painted()
            self._draw_robot()
        except (ValueError, tk.TclError) as exc:
            messagebox.showerror("Ошибка ввода", f"Некорректные данные: {exc}")

    # ---------- Интерфейс ----------
    def _build_ui(self) -> None:
        """Собирает панель управления: кнопки, текстовая область, скорость."""
        canvas_w = GRID_SIZE * CELL_SIZE
        self.canvas = tk.Canvas(self.root, width=canvas_w, height=canvas_w, bg="white")
        self.canvas.grid(row=0, column=0, rowspan=3, padx=8, pady=8)

        btn_frame = ttk.Frame(self.root)
        btn_frame.grid(row=0, column=1, sticky="n", padx=8, pady=8)
        ttk.Label(btn_frame, text="Команды:").pack(anchor="w")
        for cmd in VALID_COMMANDS:
            ttk.Button(btn_frame, text=cmd, width=10,
                       command=lambda c=cmd: self.add_command(c)).pack(pady=2)

        ttk.Label(self.root, text="Программа (по одной команде в строке):") \
            .grid(row=1, column=1, sticky="w", padx=8)
        self.text = tk.Text(self.root, width=22, height=8, font=("Consolas", 11))
        self.text.grid(row=2, column=1, padx=8, pady=(0, 8))

        bottom = ttk.Frame(self.root)
        bottom.grid(row=3, column=0, columnspan=2, sticky="ew", padx=8, pady=(0, 8))
        ttk.Button(bottom, text="▶ ПУСК", command=self.run_program).pack(side="left")
        ttk.Button(bottom, text="Сброс", command=self.reset_all).pack(side="left", padx=6)
        ttk.Label(bottom, text="Скорость, мс:").pack(side="left", padx=(12, 2))
        self.speed = tk.Scale(bottom, from_=50, to=1000, orient="horizontal",
                              length=160, showvalue=False)
        self.speed.set(300)
        self.speed.pack(side="left")

    # ---------- Отрисовка ----------
    def _draw_field(self) -> None:
        """Рисует сетку 8x8 и сохраняет id клеток."""
        self.cell_ids = []
        for r in range(GRID_SIZE):
            row_ids: list[int] = []
            for c in range(GRID_SIZE):
                x1, y1 = c * CELL_SIZE, r * CELL_SIZE
                rect_id = self.canvas.create_rectangle(
                    x1, y1, x1 + CELL_SIZE, y1 + CELL_SIZE, outline="#cccccc")
                row_ids.append(rect_id)
            self.cell_ids.append(row_ids)

    def _draw_robot(self) -> None:
        """Рисует робота (синий круг) в текущей клетке."""
        self.canvas.delete(self.robot_id)
        x = self.robot.col * CELL_SIZE + CELL_SIZE // 2
        y = self.robot.row * CELL_SIZE + CELL_SIZE // 2
        self.robot_id = self.canvas.create_oval(
            x - 14, y - 14, x + 14, y + 14, fill="#1f77b4", outline="white", width=2)

    def _redraw_painted(self) -> None:
        """Перекрашивает закрашенные клетки."""
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                color = "#ffb347" if (r, c) in self.robot.painted else "white"
                self.canvas.itemconfigure(self.cell_ids[r][c], fill=color)

    # ---------- Ввод команд ----------
    def add_command(self, cmd: str) -> None:
        """Кнопка добавляет команду в текстовое поле и в линейный список."""
        if self.running:
            return
        self.text.insert("end", cmd + "\n")
        self.commands.append(cmd)

    def parse_program(self) -> None:
        """Собирает линейный список из текстового поля с валидацией.

        Raises:
            InvalidCommandError: если найдена неизвестная команда.
        """
        self.commands.clear()
        raw: str = self.text.get("1.0", "end-1c")
        for i, line in enumerate(raw.splitlines(), start=1):
            token = line.strip().upper()
            if not token:
                continue
            if token not in VALID_COMMANDS:
                raise InvalidCommandError(i, line.strip())
            self.commands.append(token)

    # ---------- Выполнение ----------
    def run_program(self) -> None:
        """Кнопка ПУСК: парсит программу и запускает пошаговое выполнение."""
        if self.running:
            messagebox.showwarning("Уже выполняется", "Программа ещё не завершилась.")
            return
        try:
            self.parse_program()
            if len(self.commands) == 0:
                messagebox.showinfo("Пусто", "Программа пуста — добавьте команды.")
                return
        except InvalidCommandError as exc:
            messagebox.showerror("Ошибка в программе", str(exc))
            return

        self.running = True
        self._iter = iter(self.commands)
        self._execute_next()

    def _execute_next(self) -> None:
        """Выполняет следующую команду; останавливается при ошибке."""
        assert self._iter is not None
        try:
            cmd: str | None = next(self._iter, None)  # type: ignore[call-overload]
        except StopIteration:
            cmd = None

        if cmd is None:  # список исчерпан — успех
            self.running = False
            self._iter = None
            messagebox.showinfo("Готово", "Программа выполнена успешно.")
            return

        try:
            if cmd == "ЗАКРАСЬ":
                self.robot.paint()
                self._redraw_painted()
            else:
                self.robot.move(cmd)
                self._draw_robot()
        except WallCollisionError as exc:
            self.running = False
            self._iter = None
            messagebox.showerror("Ошибка выполнения", str(exc))
            return

        self.root.after(int(self.speed.get()), self._execute_next)

    def reset_all(self) -> None:
        """Полный сброс: поле, список, текстовое поле, позиция робота."""
        if self.running:
            messagebox.showwarning("Нельзя", "Дождитесь окончания выполнения.")
            return
        self.commands.clear()
        self.text.delete("1.0", "end")
        self.robot.reset()
        self._redraw_painted()
        self._draw_robot()


def main() -> None:
    """Точка входа."""
    root = tk.Tk()
    RobotApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()