# OpenAI Agents Starter

This repo now has:
- `agents/starter.py`: single-agent minimal example.
- `agents/multi_agents.py`: multi-agent examples (pipeline + handoff routing).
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
