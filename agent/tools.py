"""Реестр инструментов агента: регистрация, схемы для LLM, безопасный вызов."""
from __future__ import annotations

import ast
import operator
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    func: Callable[..., str]


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, name: str, description: str, input_schema: dict):
        """Декоратор для регистрации функции-инструмента."""
        def wrap(func: Callable[..., str]) -> Callable[..., str]:
            self._tools[name] = Tool(name, description, input_schema, func)
            return func

        return wrap

    def schemas(self) -> list[dict]:
        """Схемы в формате Anthropic tool-use."""
        return [
            {"name": t.name, "description": t.description, "input_schema": t.input_schema}
            for t in self._tools.values()
        ]

    def names(self) -> list[str]:
        return list(self._tools)

    def call(self, name: str, args: dict) -> str:
        if name not in self._tools:
            return f"Ошибка: инструмент '{name}' не найден."
        try:
            return str(self._tools[name].func(**args))
        except Exception as e:  # noqa: BLE001 — ошибку инструмента возвращаем модели, не роняем цикл
            return f"Ошибка инструмента '{name}': {e}"


# --- Набор безопасных инструментов по умолчанию ---

_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def _safe_eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_safe_eval(node.left), _safe_eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_safe_eval(node.operand))
    raise ValueError("Недопустимое выражение")


def build_default_registry(memory=None) -> ToolRegistry:
    """Собрать реестр с базовыми инструментами. memory — для remember/recall."""
    reg = ToolRegistry()

    @reg.register(
        "calculator",
        "Вычислить арифметическое выражение (+ - * / ** %). Пример: '2 * (3 + 4)'.",
        {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]},
    )
    def calculator(expression: str) -> str:
        return str(_safe_eval(ast.parse(expression, mode="eval").body))

    @reg.register(
        "current_time",
        "Вернуть текущие дату и время в UTC (ISO 8601).",
        {"type": "object", "properties": {}},
    )
    def current_time() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    if memory is not None:
        @reg.register(
            "remember",
            "Сохранить факт в долговременную память по ключу.",
            {"type": "object", "properties": {"key": {"type": "string"}, "value": {"type": "string"}},
             "required": ["key", "value"]},
        )
        def remember(key: str, value: str) -> str:
            memory.set_fact(key, value)
            return f"Запомнил: {key} = {value}"

        @reg.register(
            "recall",
            "Достать ранее сохранённый факт по ключу.",
            {"type": "object", "properties": {"key": {"type": "string"}}, "required": ["key"]},
        )
        def recall(key: str) -> str:
            return memory.get_fact(key) or f"По ключу '{key}' ничего не сохранено."

    return reg
