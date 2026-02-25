#!/usr/bin/env python3
"""Minimal OpenAI Agents SDK starter script."""

from __future__ import annotations

import os
import sys

from agents import Agent, Runner


def main() -> int:
    if not os.getenv("OPENAI_API_KEY"):
        print("Missing OPENAI_API_KEY. Export it and run again.", file=sys.stderr)
        return 1

    prompt = " ".join(sys.argv[1:]).strip()
    if not prompt:
        prompt = "Write a one-sentence welcome message for a personal website."

    agent = Agent(
        name="Starter Agent",
        instructions="You are a concise assistant. Return plain text only.",
        model="gpt-4.1-mini",
    )

    try:
        result = Runner.run_sync(agent, prompt)
    except Exception as exc:
        print(f"Agent run failed: {exc}", file=sys.stderr)
        return 1

    print(result.final_output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
