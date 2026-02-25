#!/usr/bin/env python3
"""A practical agent with a reusable local utility toolbox."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any

from agents import Agent, Runner, function_tool

import agent_tools

MODEL = "gpt-4.1-mini"


def _tool_output(payload: dict[str, Any]) -> str:
    return agent_tools.as_pretty_json(payload)


def _run_tool(fn: Any, *args: Any, **kwargs: Any) -> str:
    try:
        data = fn(*args, **kwargs)
    except Exception as exc:
        return _tool_output({"ok": False, "error": str(exc)})
    return _tool_output({"ok": True, "result": data})


@function_tool
def get_current_datetime(timezone_name: str = "UTC") -> str:
    """Return current date/time in a specific IANA timezone, e.g. UTC or America/New_York."""
    return _run_tool(agent_tools.current_datetime, timezone_name)


@function_tool
def list_workspace(
    path: str = ".",
    recursive: bool = False,
    include_hidden: bool = False,
    max_entries: int = agent_tools.DEFAULT_MAX_ENTRIES,
) -> str:
    """List files or directories in the workspace."""
    return _run_tool(
        agent_tools.list_workspace,
        path,
        recursive,
        include_hidden,
        max_entries,
        Path.cwd(),
    )


@function_tool
def read_file_excerpt(
    path: str,
    start_line: int = 1,
    end_line: int = agent_tools.DEFAULT_MAX_LINES,
    max_chars: int = agent_tools.DEFAULT_MAX_CHARS,
) -> str:
    """Read a range of lines from a text file with line numbers."""
    return _run_tool(
        agent_tools.read_file_excerpt,
        path,
        start_line,
        end_line,
        max_chars,
        Path.cwd(),
    )


@function_tool
def search_workspace(
    pattern: str,
    path: str = ".",
    max_results: int = agent_tools.DEFAULT_MAX_RESULTS,
) -> str:
    """Search text content in workspace files."""
    return _run_tool(
        agent_tools.search_workspace,
        pattern,
        path,
        max_results,
        Path.cwd(),
    )


@function_tool
def git_status(path: str = ".") -> str:
    """Return compact git branch and changed-file info for a path."""
    return _run_tool(agent_tools.git_status_summary, path, Path.cwd())


def build_agent(model: str = MODEL) -> Agent:
    return Agent(
        name="Power Agent",
        model=model,
        instructions=(
            "You are a pragmatic assistant with local repo tools.\n"
            "Use tools before making claims about local files.\n"
            "Prefer search_workspace first, then read_file_excerpt for details.\n"
            "Keep answers concise and actionable."
        ),
        tools=[
            get_current_datetime,
            list_workspace,
            read_file_excerpt,
            search_workspace,
            git_status,
        ],
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt", nargs="*", help="Prompt for the agent")
    parser.add_argument("--model", default=MODEL, help="Model name")
    args = parser.parse_args()

    if not os.getenv("OPENAI_API_KEY"):
        print("Missing OPENAI_API_KEY. Export it and run again.", file=sys.stderr)
        return 1

    prompt = " ".join(args.prompt).strip()
    if not prompt:
        prompt = "Inspect this workspace and list three useful next actions."

    agent = build_agent(args.model)

    try:
        result = Runner.run_sync(agent, prompt)
    except Exception as exc:
        print(f"Agent run failed: {exc}", file=sys.stderr)
        return 1

    print(result.final_output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
