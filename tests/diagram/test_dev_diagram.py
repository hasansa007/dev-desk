#!/usr/bin/env python3
"""Tests for `dev diagram check` — run with: PYTHONPATH=. python3 tests/diagram/test_dev_diagram.py"""

import os
import shutil
import sys
import tempfile
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, REPO_ROOT)

from scripts.dev import diagram_parse, diagram_problems  # noqa: E402

DIAGRAM = """---
type: diagram
kind: dataflow
---

# Build

```mermaid
flowchart LR
  %% a comment
  subgraph app [App]
    ui[Screen]
  end
  api(API) --> db[(Store)]
  ui --> api
```

## Evidence

| Node | Source |
|---|---|
| ui | `src/ui.txt` |
| api | `src/api.txt:2-3` |
| db | `src/db.txt:1`, `src` |
"""


class Parse(unittest.TestCase):
    def test_reads_nodes_once_and_skips_subgraph_and_comments(self):
        nodes, evidence, none = diagram_parse(DIAGRAM)
        self.assertEqual(nodes, ["ui", "api", "db"])
        self.assertEqual(evidence["db"], ["src/db.txt:1", "src"])
        self.assertFalse(none)

    def test_words_inside_labels_are_not_nodes(self):
        nodes, _, _ = diagram_parse("```mermaid\nflowchart LR\n  a[Screen (main)] -->|calls x(y)| b{ok?}\n```\n")
        self.assertEqual(nodes, ["a", "b"])


class Check(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        os.makedirs(os.path.join(self.root, "src"))
        for name, lines in (("ui.txt", 1), ("api.txt", 3), ("db.txt", 1)):
            with open(os.path.join(self.root, "src", name), "w") as fh:
                fh.write("x\n" * lines)
        self.path = os.path.join(self.root, "d.md")

    def check(self, text):
        with open(self.path, "w") as fh:
            fh.write(text)
        return diagram_problems(self.path, self.root)

    def test_a_current_diagram_passes(self):
        self.assertEqual(self.check(DIAGRAM), [])

    def test_a_moved_file_fails(self):
        os.remove(os.path.join(self.root, "src", "ui.txt"))
        self.assertEqual(self.check(DIAGRAM), ["node `ui`: src/ui.txt does not exist"])

    def test_a_range_past_the_end_fails(self):
        out = self.check(DIAGRAM.replace("api.txt:2-3", "api.txt:2-9"))
        self.assertEqual(out, ["node `api`: src/api.txt has 3 lines, cited 2-9"])

    def test_a_node_without_evidence_fails(self):
        out = self.check(DIAGRAM.replace("| ui | `src/ui.txt` |\n", ""))
        self.assertEqual(out, ["node `ui` has no Evidence row"])

    def test_evidence_for_a_node_that_is_not_drawn_fails(self):
        out = self.check(DIAGRAM + "| gone | `src/ui.txt` |\n")
        self.assertEqual(out, ["Evidence row `gone` is not a node in the diagram"])

    def test_no_mermaid_block_fails(self):
        self.assertEqual(len(self.check("# empty\n")), 1)

    def test_a_description_only_diagram_skips_evidence(self):
        text = DIAGRAM.replace("kind: dataflow", "kind: dataflow\nevidence: none").split("## Evidence")[0]
        self.assertEqual(self.check(text), [])


if __name__ == "__main__":
    unittest.main()
