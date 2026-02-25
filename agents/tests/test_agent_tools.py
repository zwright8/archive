#!/usr/bin/env python3

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import agent_tools


class AgentToolsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmpdir.name)
        (self.root / "notes.txt").write_text(
            "one line\nsecond line with Alpha\nthird line with beta\n",
            encoding="utf-8",
        )
        (self.root / ".hidden.txt").write_text("secret\n", encoding="utf-8")
        (self.root / "subdir").mkdir()
        (self.root / "subdir" / "todo.md").write_text(
            "- [ ] ship feature\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_list_workspace_non_recursive_hides_hidden(self) -> None:
        result = agent_tools.list_workspace(workspace_root=self.root)
        paths = {entry["path"] for entry in result["entries"]}

        self.assertIn("notes.txt", paths)
        self.assertIn("subdir", paths)
        self.assertNotIn(".hidden.txt", paths)

    def test_read_file_excerpt_respects_line_window(self) -> None:
        result = agent_tools.read_file_excerpt(
            path="notes.txt",
            start_line=2,
            end_line=3,
            workspace_root=self.root,
        )

        self.assertEqual(result["start_line"], 2)
        self.assertEqual(result["end_line"], 3)
        self.assertIn("2: second line with Alpha", result["content"])
        self.assertIn("3: third line with beta", result["content"])
        self.assertNotIn("1: one line", result["content"])

    def test_search_workspace_finds_case_insensitive_by_default(self) -> None:
        result = agent_tools.search_workspace(
            pattern="alpha",
            workspace_root=self.root,
        )

        self.assertGreaterEqual(result["count"], 1)
        match_text = "\n".join(match["text"] for match in result["matches"])
        self.assertIn("Alpha", match_text)

    def test_rejects_paths_outside_workspace(self) -> None:
        with self.assertRaises(agent_tools.ToolInputError):
            agent_tools.read_file_excerpt(
                path="../outside.txt",
                workspace_root=self.root,
            )

    def test_invalid_timezone_raises(self) -> None:
        with self.assertRaises(agent_tools.ToolInputError):
            agent_tools.current_datetime("Mars/OlympusMons")

    def test_git_status_raises_in_non_repo(self) -> None:
        with self.assertRaises(agent_tools.ToolInputError):
            agent_tools.git_status_summary(workspace_root=self.root)


if __name__ == "__main__":
    unittest.main()

