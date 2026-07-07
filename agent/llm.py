"""Бэкенды LLM: единый интерфейс для цикла агента.

- AnthropicBackend — реальный tool-use через Claude.
- EchoBackend — детерминированный, без сети: если сообщение начинается с имени
  инструмента ("calculator 2+2"), вызывает его; иначе отвечает эхом. Нужен для
  тестов и знакомства с механикой без API-ключа.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ToolCall:
    id: str
    name: str
    args: dict


@dataclass
class LLMResponse:
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)

    @property
    def wants_tools(self) -> bool:
        return bool(self.tool_calls)


class Backend:
    def generate(self, system: str, messages: list[dict], tools: list[dict]) -> LLMResponse:  # noqa: D401
        raise NotImplementedError


class AnthropicBackend(Backend):
    def __init__(self, api_key: str, model: str) -> None:
        import anthropic

        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def generate(self, system: str, messages: list[dict], tools: list[dict]) -> LLMResponse:
        resp = self.client.messages.create(
            model=self.model, max_tokens=1024, system=system, messages=messages, tools=tools
        )
        text_parts, calls = [], []
        for block in resp.content:
            if block.type == "text":
                text_parts.append(block.text)
            elif block.type == "tool_use":
                calls.append(ToolCall(id=block.id, name=block.name, args=block.input))
        return LLMResponse(text="".join(text_parts), tool_calls=calls)


class EchoBackend(Backend):
    """Детерминированный бэкенд без сети. Понимает 'имя_инструмента аргумент'."""

    _CALL_ID = "echo-call"

    def generate(self, system: str, messages: list[dict], tools: list[dict]) -> LLMResponse:
        last = _last_user_text(messages)
        # результат инструмента уже пришёл -> формулируем финальный ответ
        if _last_is_tool_result(messages):
            return LLMResponse(text=f"Готово. Результат: {_last_tool_result_text(messages)}")

        tool_names = {t["name"] for t in tools}
        head, _, rest = last.partition(" ")
        if head in tool_names:
            args = _guess_args(head, rest.strip())
            return LLMResponse(tool_calls=[ToolCall(id=self._CALL_ID, name=head, args=args)])
        return LLMResponse(text=f"(echo) Вы сказали: {last}")


def _guess_args(tool: str, raw: str) -> dict:
    if tool == "calculator":
        return {"expression": raw}
    if tool == "remember":
        key, _, value = raw.partition("=")
        return {"key": key.strip(), "value": value.strip()}
    if tool == "recall":
        return {"key": raw}
    return {}


def _last_user_text(messages: list[dict]) -> str:
    for m in reversed(messages):
        if m["role"] == "user" and isinstance(m["content"], str):
            return m["content"]
    return ""


def _last_is_tool_result(messages: list[dict]) -> bool:
    if not messages:
        return False
    content = messages[-1]["content"]
    return isinstance(content, list) and any(
        isinstance(b, dict) and b.get("type") == "tool_result" for b in content
    )


def _last_tool_result_text(messages: list[dict]) -> str:
    for b in messages[-1]["content"]:
        if isinstance(b, dict) and b.get("type") == "tool_result":
            return b["content"]
    return ""
