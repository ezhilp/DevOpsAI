from __future__ import annotations

import asyncio

from app.agents import supervisor_agent
from app.config.prompts import REASONING_SYSTEM_PROMPT


def test_read_only_pod_details_prompt_routes_to_reasoning_without_llm(monkeypatch):
    async def fail_get_supervisor():
        raise AssertionError("LLM supervisor should not be called for obvious read requests")

    monkeypatch.setattr(supervisor_agent, "get_supervisor", fail_get_supervisor)

    route = asyncio.run(
        supervisor_agent.route_prompt(
            "get details of pod mcp-jungle-5f86f94c47-28wtl "
            "from ns devops-ai-platform from cluster local"
        )
    )

    assert route == "reasoning"


def test_action_prompt_routes_to_action_without_llm(monkeypatch):
    async def fail_get_supervisor():
        raise AssertionError("LLM supervisor should not be called for obvious action requests")

    monkeypatch.setattr(supervisor_agent, "get_supervisor", fail_get_supervisor)

    route = asyncio.run(
        supervisor_agent.route_prompt(
            "delete pod mcp-jungle-5f86f94c47-28wtl from namespace devops-ai-platform"
        )
    )

    assert route == "action"


def test_unknown_prompt_still_uses_supervisor_llm(monkeypatch):
    class FakeResponse:
        content = "reasoning"

    class FakeSupervisor:
        async def ainvoke(self, messages):
            return FakeResponse()

    async def fake_get_supervisor():
        return FakeSupervisor()

    monkeypatch.setattr(supervisor_agent, "get_supervisor", fake_get_supervisor)

    route = asyncio.run(supervisor_agent.route_prompt("hello"))

    assert route == "reasoning"


def test_keyword_action_overrides_read_terms():
    assert supervisor_agent.route_with_keywords("restart pod demo and show status") == "action"


def test_reasoning_prompt_requires_tool_calls_for_details():
    assert "call the matching read-only tool before answering" in REASONING_SYSTEM_PROMPT
    assert "Never answer with an example tool command" in REASONING_SYSTEM_PROMPT
