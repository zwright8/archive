#!/usr/bin/env python3
"""Examples for running multiple agents with the OpenAI Agents SDK."""

from __future__ import annotations

import os
import sys

from agents import Agent, Runner

MODEL = "gpt-4.1-mini"


def require_api_key() -> bool:
    if os.getenv("OPENAI_API_KEY"):
        return True
    print("Missing OPENAI_API_KEY. Export it and run again.", file=sys.stderr)
    return False


def run_pipeline(topic: str) -> str:
    """Three-agent deterministic pipeline: planner -> writer -> reviewer."""
    planner = Agent(
        name="Planner",
        instructions=(
            "Create a compact outline with 3 bullets. "
            "Return only the outline."
        ),
        model=MODEL,
    )

    writer = Agent(
        name="Writer",
        instructions=(
            "Write concise marketing copy from an outline. "
            "Return plain text only."
        ),
        model=MODEL,
    )

    reviewer = Agent(
        name="Reviewer",
        instructions=(
            "Improve clarity and tighten wording. "
            "Return final revised copy only."
        ),
        model=MODEL,
    )

    plan = Runner.run_sync(
        planner,
        f"Create an outline for this topic: {topic}",
    ).final_output

    draft = Runner.run_sync(
        writer,
        f"Topic: {topic}\n\nOutline:\n{plan}\n\nWrite the first draft.",
    ).final_output

    final = Runner.run_sync(
        reviewer,
        f"Topic: {topic}\n\nOutline:\n{plan}\n\nDraft:\n{draft}",
    ).final_output

    return str(final)


def run_handoff(request: str) -> tuple[str, str]:
    """Auto-routing setup where a triage agent hands off to specialists."""
    sales = Agent(
        name="Sales Agent",
        handoff_description="Handles pricing, plans, and purchase questions.",
        instructions=(
            "Answer as a sales specialist. "
            "Keep answers short and specific."
        ),
        model=MODEL,
    )

    support = Agent(
        name="Support Agent",
        handoff_description="Handles setup, errors, and troubleshooting.",
        instructions=(
            "Answer as a support specialist. "
            "Give practical next steps."
        ),
        model=MODEL,
    )

    triage = Agent(
        name="Triage Agent",
        instructions=(
            "Route the user to the best specialist via handoff. "
            "If unclear, ask one clarifying question."
        ),
        handoffs=[sales, support],
        model=MODEL,
    )

    result = Runner.run_sync(triage, request)
    return result.last_agent.name, str(result.final_output)


def main() -> int:
    if not require_api_key():
        return 1

    mode = "pipeline"
    user_input = ""

    if len(sys.argv) >= 2:
        mode = sys.argv[1].strip().lower()
    if len(sys.argv) >= 3:
        user_input = " ".join(sys.argv[2:]).strip()

    if mode == "pipeline":
        topic = user_input or "launching my personal website"
        print(run_pipeline(topic))
        return 0

    if mode == "handoff":
        request = user_input or "How much does your team plan cost per month?"
        agent_name, answer = run_handoff(request)
        print(f"[handled by: {agent_name}]")
        print(answer)
        return 0

    print("Usage: python agents/multi_agents.py [pipeline|handoff] \"your prompt\"")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
