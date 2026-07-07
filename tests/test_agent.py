"""Тесты цикла агента на EchoBackend (детерминированно, без сети)."""
import pytest

from agent.agent import Agent
from agent.llm import EchoBackend
from agent.memory import Memory
from agent.tools import build_default_registry, _safe_eval
import ast


@pytest.fixture
def agent(tmp_path):
    mem = Memory(str(tmp_path / "t.db"))
    reg = build_default_registry(mem)
    return Agent(EchoBackend(), reg, mem, session="test")


def test_calculator_tool_loop(agent):
    out = agent.run("calculator 2*(3+4)")
    assert "14" in out


def test_memory_remember_recall(agent):
    agent.run("remember столица=Москва")
    out = agent.run("recall столица")
    assert "Москва" in out


def test_plain_echo(agent):
    out = agent.run("привет")
    assert "привет" in out.lower()


def test_safe_eval_rejects_code():
    with pytest.raises(ValueError):
        _safe_eval(ast.parse("__import__('os')", mode="eval").body)


def test_persistence_across_instances(tmp_path):
    db = str(tmp_path / "p.db")
    mem = Memory(db)
    Agent(EchoBackend(), build_default_registry(mem), mem, session="s").run("remember x=42")
    mem.close()
    mem2 = Memory(db)
    assert mem2.get_fact("x") == "42"
