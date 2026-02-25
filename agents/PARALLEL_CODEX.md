# Run Parallel Codex Workers

This setup lets you run many Codex agents at once, each in its own git worktree/branch.

## 1) Create or edit worker prompts

Prompts live in:
- `codex-jobs/*.prompt.md`

Each file is one worker task.

## 2) Launch workers in parallel

```bash
bash scripts/codex-parallel.sh -j 3
```

Useful options:
- `-j 8` for higher concurrency
- `-m gpt-5-codex` to force a model
- `--base-branch main` to branch from a specific base
- `--state-dir codex-state` to choose artifact location
- `--branch-prefix codex/` to control branch namespace
- `--dry-run` to create worktrees and outputs without making API calls

## 3) Review results

Each run stores artifacts in:
- `codex-state/runs/<run-id>/summary.tsv`
- `codex-state/runs/<run-id>/<job>.final.txt`
- `codex-state/runs/<run-id>/<job>.events.jsonl`
- `codex-state/runs/<run-id>/<job>.stderr.log`

Worker worktrees live in:
- `codex-state/worktrees/<run-id>/<job>`

Inspect a worker:

```bash
git -C codex-state/worktrees/<run-id>/<job> status
git -C codex-state/worktrees/<run-id>/<job> diff
```

## 4) Merge what you want

From each worktree, commit if needed, then bring changes back however you prefer (merge/cherry-pick/manual).

## Notes

- Narrow prompts by file scope for best parallel throughput.
- Keep prompts independent to avoid merge conflicts.
- Start with `-j 3`, then increase to `-j 10`+ as your prompts become cleaner.
- If a local branch named `codex` already exists, the script auto-falls back to `codex-parallel/`.
