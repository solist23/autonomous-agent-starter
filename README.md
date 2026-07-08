# 🤖 autonomous-agent-starter

> **EN:** Minimal, dependency-light framework for autonomous LLM agents. Observe → decide → act loop on Anthropic tool-use, a clean tool registry, SQLite memory (episodic log + long-term facts), step limits and logging. Pluggable LLM backends — runs deterministically **without an API key** for tests and demos.

**RU:** Компактный каркас автономных LLM-агентов. Цикл **наблюдение → решение → действие** на tool-use, аккуратный реестр инструментов, память в SQLite (лог диалога + долговременные факты), лимит шагов и логирование. Сменные LLM-бэкенды — работает детерминированно **без API-ключа** для тестов и демо.

![Python](https://img.shields.io/badge/python-3.11+-blue) ![Anthropic](https://img.shields.io/badge/Anthropic-tool_use-d97757) ![License](https://img.shields.io/badge/license-MIT-green)

## Зачем

Готовая основа, чтобы за час собрать своего агента: добавляешь инструменты в реестр — и цикл сам решает, когда их вызвать. Память переживает перезапуск. Тот же скелет масштабируется до продакшн-агентов (мониторинг, ресёрч, автоматизация).

## Архитектура

```
             ┌───────────────────────────── Agent.run() ─────────────────────────────┐
 user ──▶ log(memory) ──▶ backend.generate(system, history, tools)                    │
             ▲                        │                                                │
             │                 tool_use? ──да──▶ registry.call(tool) ──▶ tool_result ──┘ (цикл)
             │                        └──нет──▶ финальный ответ ──▶ log(memory) ──▶ user
             └──────────────────── recent(session) ── SQLite memory ───────────────────┘
```

Компоненты:
- **`agent.py`** — цикл ReAct с защитой от зацикливания (`max_steps`)
- **`tools.py`** — `ToolRegistry` (+ декоратор `@register`), безопасный калькулятор, время, `remember/recall`
- **`memory.py`** — SQLite: эпизодический лог + факты (key/value)
- **`llm.py`** — `AnthropicBackend` (реальный tool-use) и `EchoBackend` (детерминированный, без сети)

## Быстрый старт

```bash
git clone https://github.com/snowmanbs2005-bit/autonomous-agent-starter
cd autonomous-agent-starter
pip install -r requirements.txt
python -m agent.cli
```

Без ключа (Echo-режим) попробуй:

```
Вы: calculator 2*(3+4)
Агент: Готово. Результат: 14
Вы: remember город=Москва
Вы: recall город
Агент: Готово. Результат: Москва
```

С ключом Anthropic (впиши `ANTHROPIC_API_KEY` в `.env`) — пиши обычными фразами, модель сама выберет инструменты.

## Добавить свой инструмент

```python
@registry.register(
    "weather",
    "Погода в городе.",
    {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]},
)
def weather(city: str) -> str:
    return f"В городе {city} +20°C"
```

Всё — агент увидит инструмент и вызовет его сам, когда он релевантен.

## Тесты

```bash
pip install pytest
pytest
```

Тесты гоняют полный цикл на `EchoBackend` — без сети и ключей.

## Связь с другими проектами

Этот каркас — фундамент для более крупных агентов: подключите `rag-assistant` как источник знаний (семантическая память) или `universal-scraper` как инструмент сбора данных.

## Лицензия

MIT © devforge-lab
