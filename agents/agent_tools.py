#!/usr/bin/env python3
"""Reusable utility functions for local agent workflows."""

from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_MAX_ENTRIES = 200
DEFAULT_MAX_LINES = 250
DEFAULT_MAX_RESULTS = 200
DEFAULT_MAX_CHARS = 12_000


class ToolInputError(ValueError):
    """Raised when tool inputs are invalid or unsafe."""


def as_pretty_json(data: dict[str, Any]) -> str:
    """Return deterministic JSON text for model-visible tool output."""
    return json.dumps(data, indent=2, sort_keys=True)


def _workspace_root(workspace_root: Path | None = None) -> Path:
    return (workspace_root or Path.cwd()).resolve()


def _resolve_within_workspace(
    path: str | Path,
    workspace_root: Path | None = None,
) -> Path:
    root = _workspace_root(workspace_root)
    candidate = Path(path)
    resolved = (root / candidate).resolve() if not candidate.is_absolute() else candidate.resolve()
    if resolved != root and root not in resolved.parents:
        raise ToolInputError(f"path '{path}' is outside workspace root '{root}'.")
    return resolved


def _entry_payload(path: Path, root: Path) -> dict[str, Any]:
    rel_path = "." if path == root else str(path.relative_to(root))
    kind = "dir" if path.is_dir() else "file" if path.is_file() else "other"
    payload: dict[str, Any] = {
        "path": rel_path,
        "kind": kind,
    }
    if path.is_file():
        payload["size_bytes"] = path.stat().st_size
    return payload


def current_datetime(timezone_name: str = "UTC") -> dict[str, Any]:
    """Return the current timestamp in the requested timezone."""
    try:
        tz = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as exc:
        raise ToolInputError(f"unknown timezone: {timezone_name}") from exc

    now = datetime.now(tz)
    return {
        "timezone": timezone_name,
        "iso": now.isoformat(),
        "unix": int(now.timestamp()),
    }


def list_workspace(
    path: str = ".",
    recursive: bool = False,
    include_hidden: bool = False,
    max_entries: int = DEFAULT_MAX_ENTRIES,
    workspace_root: Path | None = None,
) -> dict[str, Any]:
    """List files/dirs in a workspace-safe way."""
    if max_entries < 1:
        raise ToolInputError("max_entries must be >= 1")

    root = _workspace_root(workspace_root)
    target = _resolve_within_workspace(path, root)
    if not target.exists():
        raise ToolInputError(f"path not found: {path}")

    if target.is_file():
        return {
            "path": "." if target == root else str(target.relative_to(root)),
            "entries": [_entry_payload(target, root)],
            "truncated": False,
        }

    iterator = target.rglob("*") if recursive else target.iterdir()
    entries: list[dict[str, Any]] = []
    truncated = False

    for item in sorted(iterator):
        rel = item.relative_to(root)
        if not include_hidden and any(part.startswith(".") for part in rel.parts):
            continue
        entries.append(_entry_payload(item, root))
        if len(entries) >= max_entries:
            truncated = True
            break

    return {
        "path": "." if target == root else str(target.relative_to(root)),
        "entries": entries,
        "truncated": truncated,
    }


def read_file_excerpt(
    path: str,
    start_line: int = 1,
    end_line: int = DEFAULT_MAX_LINES,
    max_chars: int = DEFAULT_MAX_CHARS,
    workspace_root: Path | None = None,
) -> dict[str, Any]:
    """Read a range of file lines with line numbers."""
    if start_line < 1:
        raise ToolInputError("start_line must be >= 1")
    if end_line < start_line:
        raise ToolInputError("end_line must be >= start_line")
    if max_chars < 1:
        raise ToolInputError("max_chars must be >= 1")

    root = _workspace_root(workspace_root)
    target = _resolve_within_workspace(path, root)
    if not target.exists():
        raise ToolInputError(f"file not found: {path}")
    if not target.is_file():
        raise ToolInputError(f"path is not a file: {path}")

    lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    selected = lines[start_line - 1 : end_line]

    rendered: list[str] = []
    used_chars = 0
    truncated = False
    for line_no, line in enumerate(selected, start=start_line):
        entry = f"{line_no:>5}: {line}"
        size = len(entry) + 1
        if used_chars + size > max_chars:
            truncated = True
            break
        rendered.append(entry)
        used_chars += size

    actual_end = start_line + len(rendered) - 1 if rendered else start_line - 1
    return {
        "path": "." if target == root else str(target.relative_to(root)),
        "start_line": start_line,
        "end_line": actual_end,
        "total_lines": len(lines),
        "truncated": truncated,
        "content": "\n".join(rendered),
    }


def _search_workspace_python(
    pattern: str,
    target: Path,
    root: Path,
    max_results: int,
) -> tuple[list[dict[str, Any]], bool]:
    flags = 0 if any(ch.isupper() for ch in pattern) else re.IGNORECASE
    try:
        regex = re.compile(pattern, flags)
    except re.error:
        regex = re.compile(re.escape(pattern), flags)

    candidates = [target] if target.is_file() else sorted(target.rglob("*"))
    results: list[dict[str, Any]] = []

    for file_path in candidates:
        if not file_path.is_file():
            continue
        rel = file_path.relative_to(root)
        if any(part.startswith(".") for part in rel.parts):
            continue
        for line_no, line in enumerate(
            file_path.read_text(encoding="utf-8", errors="replace").splitlines(),
            start=1,
        ):
            if not regex.search(line):
                continue
            results.append(
                {
                    "path": str(rel),
                    "line": line_no,
                    "text": line.strip(),
                }
            )
            if len(results) >= max_results:
                return results, True

    return results, False


def search_workspace(
    pattern: str,
    path: str = ".",
    max_results: int = DEFAULT_MAX_RESULTS,
    workspace_root: Path | None = None,
) -> dict[str, Any]:
    """Search files for pattern with ripgrep, with Python fallback."""
    if not pattern.strip():
        raise ToolInputError("pattern must not be empty")
    if max_results < 1:
        raise ToolInputError("max_results must be >= 1")

    root = _workspace_root(workspace_root)
    target = _resolve_within_workspace(path, root)
    if not target.exists():
        raise ToolInputError(f"path not found: {path}")

    cmd = ["rg", "--json", "--smart-case", pattern, str(target)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    except FileNotFoundError:
        matches, truncated = _search_workspace_python(pattern, target, root, max_results)
        return {
            "path": "." if target == root else str(target.relative_to(root)),
            "count": len(matches),
            "truncated": truncated,
            "matches": matches,
            "engine": "python",
        }

    if proc.returncode not in (0, 1):
        raise ToolInputError(proc.stderr.strip() or "rg failed")

    matches: list[dict[str, Any]] = []
    truncated = False
    for raw in proc.stdout.splitlines():
        event = json.loads(raw)
        if event.get("type") != "match":
            continue
        data = event["data"]
        file_path = Path(data["path"]["text"]).resolve()
        if file_path != root and root not in file_path.parents:
            continue
        matches.append(
            {
                "path": str(file_path.relative_to(root)),
                "line": data["line_number"],
                "text": data["lines"]["text"].rstrip("\n"),
            }
        )
        if len(matches) >= max_results:
            truncated = True
            break

    return {
        "path": "." if target == root else str(target.relative_to(root)),
        "count": len(matches),
        "truncated": truncated,
        "matches": matches,
        "engine": "rg",
    }


def git_status_summary(
    path: str = ".",
    workspace_root: Path | None = None,
) -> dict[str, Any]:
    """Return compact git status data for a workspace path."""
    root = _workspace_root(workspace_root)
    target = _resolve_within_workspace(path, root)
    git_cwd = target if target.is_dir() else target.parent

    proc = subprocess.run(
        ["git", "-C", str(git_cwd), "status", "--short", "--branch"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise ToolInputError(proc.stderr.strip() or "not a git repository")

    lines = proc.stdout.strip().splitlines()
    branch = lines[0] if lines else ""
    changes = lines[1:] if len(lines) > 1 else []
    return {
        "path": "." if target == root else str(target.relative_to(root)),
        "branch": branch,
        "change_count": len(changes),
        "changes": changes,
    }

