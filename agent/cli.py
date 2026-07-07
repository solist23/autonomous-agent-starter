"""Интерактивный REPL-демо агента.

    python -m agent.cli            # EchoBackend, если нет ключа
Примеры ввода в Echo-режиме: 'calculator 2*(3+4)', 'remember город=Москва', 'recall город'.
С ключом Anthropic пиши обычными фразами — модель сама выберет инструменты.
"""
from __future__ import annotations

import logging

from agent.agent import Agent
from agent.config import settings
from agent.llm import AnthropicBackend, EchoBackend
from agent.memory import Memory
from agent.tools import build_default_registry


def build_agent(session: str = "cli") -> Agent:
    memory = Memory(settings.db_path)
    registry = build_default_registry(memory)
    if settings.llm_enabled:
        backend = AnthropicBackend(settings.anthropic_api_key, settings.anthropic_model)
        mode = f"Anthropic ({settings.anthropic_model})"
    else:
        backend = EchoBackend()
        mode = "Echo (без ключа)"
    print(f"Агент готов. Режим: {mode}. Инструменты: {', '.join(registry.names())}")
    print("Команды: exit — выход.\n")
    return Agent(backend, registry, memory, max_steps=settings.max_steps, session=session)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    agent = build_agent()
    while True:
        try:
            text = input("Вы: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.lower() in {"exit", "quit", "выход"}:
            break
        if text:
            print("Агент:", agent.run(text), "\n")


if __name__ == "__main__":
    main()
