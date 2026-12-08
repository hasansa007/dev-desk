#!/usr/bin/env python3
"""Tests for `dev diagram check` — run with: PYTHONPATH=. python3 tests/diagram/test_dev_diagram.py"""

import os
import shutil
import sys
import tempfile
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, REPO_ROOT)

import hashlib  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402

from scripts.dev import MERMAID_JS, diagram_parse, diagram_problems, diagram_render  # noqa: E402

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

    def test_an_id_that_starts_with_end_is_still_a_node(self):
        nodes, _, _ = diagram_parse("```mermaid\nflowchart LR\n  endpoint[API] --> ending[Done]\n  end\n```\n")
        self.assertEqual(nodes, ["endpoint", "ending"])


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


class Render(Check):
    def page(self, text=DIAGRAM, slug="o/r"):
        with open(self.path, "w") as fh:
            fh.write(text)
        return diagram_render(self.path, self.root, slug)

    def data(self, page):
        return json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', page, re.S).group(1))

    def test_every_box_carries_its_sources_and_a_github_link(self):
        d = self.data(self.page(DIAGRAM.replace("kind: dataflow", "kind: dataflow\ndrawn-at: abc123")))
        self.assertEqual([n["id"] for n in d["nodes"]], ["ui", "api", "db"])
        self.assertEqual(d["evidence"]["api"][0]["url"], "https://github.com/o/r/blob/abc123/src/api.txt#L2-L3")
        self.assertEqual(d["evidence"]["db"][1]["url"], "https://github.com/o/r/tree/abc123/src")
        self.assertEqual(d["problems"], [])

    def test_shapes_become_kinds(self):
        kinds = {n["id"]: n["kind"] for n in self.data(self.page())["nodes"]}
        self.assertEqual(kinds, {"ui": "plain", "api": "run", "db": "store"})

    def test_a_br_splits_a_box_into_title_and_what_it_does(self):
        d = self.data(self.page(DIAGRAM.replace("api(API)", "api(API<br>serves the screen)")))
        api = [n for n in d["nodes"] if n["id"] == "api"][0]
        self.assertEqual((api["title"], api["sub"]), ("API", "serves the screen"))
        self.assertIn("class='nt'>API<", d["render"])

    def test_a_file_source_carries_its_lines_and_a_folder_its_entries(self):
        d = self.data(self.page())
        api = d["evidence"]["api"][0]
        self.assertEqual(api["from"], 2)
        self.assertTrue(api["code"])
        self.assertIn("api.txt", d["evidence"]["db"][1]["entries"])

    def test_no_remote_means_no_links_not_wrong_ones(self):
        d = self.data(self.page(slug=None))
        self.assertEqual(d["evidence"]["ui"][0]["url"], "")

    def test_a_stale_source_shows_on_the_page(self):
        os.remove(os.path.join(self.root, "src", "ui.txt"))
        page = self.page()
        self.assertIn("1 stale source", page)
        self.assertEqual(self.data(page)["problems"], ["node `ui`: src/ui.txt does not exist"])

    def test_the_page_is_self_contained_and_escapes_its_text(self):
        page = self.page(DIAGRAM.replace("# Build", "# Build <script>x</script>"))
        self.assertNotIn("<script>x</script>", page)
        self.assertNotIn("https://cdn", page)
        self.assertEqual(page.count("</script>"), 3)  # data, mermaid, viewer: nothing inside closes one early

    def test_the_vendored_mermaid_is_the_one_recorded(self):
        path = os.path.join(REPO_ROOT, "scripts", MERMAID_JS)
        with open(path, "rb") as fh:
            digest = hashlib.sha256(fh.read()).hexdigest()
        with open(os.path.join(REPO_ROOT, "scripts", "vendor", "README.md")) as fh:
            self.assertIn(digest, fh.read())


if __name__ == "__main__":
    unittest.main()
