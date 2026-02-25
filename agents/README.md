# OpenAI Agents Starter

This repo now has:
- `agents/starter.py`: single-agent minimal example.
- `agents/multi_agents.py`: multi-agent examples (pipeline + handoff routing).
- `agents/agent_tools.py`: reusable local utilities for agents (time, list, read, search, git status).
- `agents/power_agent.py`: function-tool powered agent wired to `agent_tools.py`.
- `agents/tests/test_agent_tools.py`: unit tests for the utility layer.
- `scripts/codex-parallel.sh`: parallel Codex worker orchestration using prompt files.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r agents/requirements.txt
```

## Run

```bash
export OPENAI_API_KEY="your_api_key_here"
python agents/starter.py "Write a short intro for my homepage."
```

If you omit the prompt argument, the script uses a default prompt.

## Power Agent Run

```bash
export OPENAI_API_KEY="your_api_key_here"
python agents/power_agent.py "Find TODOs in this workspace and summarize next actions."
```

`power_agent.py` exposes these tools:
- `get_current_datetime`
- `list_workspace`
- `read_file_excerpt`
- `search_workspace`
- `git_status`

## Tests

```bash
python -m unittest discover -s agents/tests
```

## Parallel Codex Workers

For running many Codex workers concurrently from prompt files:
- See `agents/PARALLEL_CODEX.md`

## Multi-Agent Run

Deterministic 3-step pipeline (`Planner -> Writer -> Reviewer`):

```bash
python agents/multi_agents.py pipeline "launching my portfolio website"
```

Auto-routing handoff (`Triage -> Sales/Support`):

```bash
python agents/multi_agents.py handoff "How much does your team plan cost?"
```
