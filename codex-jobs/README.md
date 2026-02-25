# Parallel Codex Job Prompts

Each `*.prompt.md` file in this folder is one worker task for `scripts/codex-parallel.sh`.

How to use:
1. Edit the prompt files so each job has a narrow scope.
2. Keep file targets mostly non-overlapping to reduce merge conflicts.
3. Run:
   `bash scripts/codex-parallel.sh -j 3`

Prompt design checklist:
- State exact files the worker is allowed to edit.
- Define clear acceptance criteria.
- Ask for tests/validation commands where possible.
- Require a short summary of changed files in the final response.
