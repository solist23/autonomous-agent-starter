"""Ядро агента: цикл наблюдение → решение → действие (ReAct на tool-use)."""
from __future__ import annotations

import logging

from agent.llm import Backend, LLMResponse
from agent.memory import Memory
from agent.tools import ToolRegistry

log = logging.getLogger(__name__)

DEFAULT_SYSTEM = (
    "Ты — автономный агент. Для получения фактов, вычислений и работы с памятью "
    "вызывай доступные инструменты, а не выдумывай. Отвечай кратко на русском."
)


class Agent:
    def __init__(
        self,
        backend: Backend,
        registry: ToolRegistry,
        memory: Memory,
        *,
        system: str = DEFAULT_SYSTEM,
        max_steps: int = 6,
        session: str = "default",
    ) -> None:
        self.backend = backend
        self.registry = registry
        self.memory = memory
        self.system = system
        self.max_steps = max_steps
        self.session = session

    def run(self, user_input: str) -> str:
        """Обработать запрос пользователя, при необходимости вызывая инструменты."""
        self.memory.log(self.session, "user", user_input)
        messages: list[dict] = self.memory.recent(self.session)
        tools = self.registry.schemas()

        for step in range(1, self.max_steps + 1):
            resp: LLMResponse = self.backend.generate(self.system, messages, tools)

            if not resp.wants_tools:
                log.info("[step %d] финальный ответ", step)
                self.memory.log(self.session, "assistant", resp.text)
                return resp.text

            # Модель попросила инструменты — исполняем и возвращаем результаты
            messages.append(_assistant_tool_msg(resp))
            results = []
            for call in resp.tool_calls:
                log.info("[step %d] tool %s(%s)", step, call.name, call.args)
                output = self.registry.call(call.name, call.args)
                results.append(
                    {"type": "tool_result", "tool_use_id": call.id, "content": output}
                )
            messages.append({"role": "user", "content": results})

        fallback = "Достигнут лимит шагов рассуждения."
        self.memory.log(self.session, "assistant", fallback)
        return fallback


def _assistant_tool_msg(resp: LLMResponse) -> dict:
    """Собрать assistant-сообщение с блоками tool_use для истории диалога."""
    content: list[dict] = []
    if resp.text:
        content.append({"type": "text", "text": resp.text})
    for call in resp.tool_calls:
        content.append({"type": "tool_use", "id": call.id, "name": call.name, "input": call.args})
    return {"role": "assistant", "content": content}
