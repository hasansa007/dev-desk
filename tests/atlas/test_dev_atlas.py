#!/usr/bin/env python3
"""Tests for `dev atlas check` and `dev atlas render` — run with: PYTHONPATH=. python3 tests/atlas/test_dev_atlas.py"""

import os
import shutil
import sys
import tempfile
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, REPO_ROOT)

import json  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402

from scripts.dev import diagram_graph, diagram_parse, diagram_problems, diagram_render  # noqa: E402

DIAGRAM = """---
type: atlas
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


class Cli(unittest.TestCase):
    def test_atlas_and_its_old_name_both_parse(self):
        from scripts.dev import build_parser
        for name in ("atlas", "diagram"):
            args = build_parser().parse_args([name, "render", "m.md", "--offline"])
            self.assertEqual((args.file, args.offline), ("m.md", True))


class Graph(unittest.TestCase):
    def test_links_keep_their_order_labels_and_groups(self):
        g = diagram_graph("""flowchart LR
  subgraph app[The app]
    ui[Screen<br>what you see] --> api(API)
  end
  api -- reads --> db[(Store)]
  api -->|writes| db
  a & b --> c
""")
        self.assertEqual([(e["from"], e["to"], e["label"]) for e in g["edges"]],
                         [("ui", "api", ""), ("api", "db", "reads"), ("api", "db", "writes"),
                          ("a", "c", ""), ("b", "c", "")])
        self.assertEqual(g["groups"], [{"id": "app", "label": "The app", "nodes": ["ui", "api"]}])
        ui = g["nodes"][0]
        self.assertEqual((ui["title"], ui["sub"], ui["kind"], ui["group"]), ("Screen", "what you see", "plain", "app"))

    def test_every_mermaid_link_form_is_read(self):
        g = diagram_graph("""flowchart LR
  a[Alpha]:::hot --> b:::cold;
  b ---> c
  c --o d
  d <--> e
  e ==> f
  f -.-> g
  g -. maybe .-> h
  h((H)) --> i>Flag] --> j{{Hex}}
""")
        self.assertEqual([(e["from"], e["to"]) for e in g["edges"]],
                         [("a", "b"), ("b", "c"), ("c", "d"), ("d", "e"), ("e", "f"), ("f", "g"), ("g", "h"),
                          ("h", "i"), ("i", "j")])
        self.assertEqual(g["edges"][6]["label"], "maybe")
        self.assertEqual({n["id"]: n["title"] for n in g["nodes"]}["i"], "Flag")

    def test_the_checker_counts_a_flag_box_and_not_the_words_inside_it(self):
        nodes, _, _ = diagram_parse("```mermaid\nflowchart LR\n  a --> i>Flag (x)]\n```\n")
        self.assertEqual(nodes, ["i"])

    def test_a_box_used_bare_before_it_is_declared_takes_its_declaration(self):
        g = diagram_graph("flowchart LR\n  a --> b\n  b(Worker)\n")
        self.assertEqual({n["id"]: (n["title"], n["kind"]) for n in g["nodes"]}, {"a": ("a", "plain"), "b": ("Worker", "run")})


class Render(Check):
    def page(self, text=DIAGRAM, slug="o/r", prs=None):
        with open(self.path, "w") as fh:
            fh.write(text)
        return diagram_render(self.path, self.root, slug, prs)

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

    def test_a_file_source_carries_its_lines_and_a_folder_its_entries(self):
        d = self.data(self.page())
        api = d["evidence"]["api"][0]
        self.assertEqual((api["from"], len(api["code"]), api["total"]), (2, 2, 3))
        self.assertIn("api.txt", d["evidence"]["db"][1]["entries"])

    def test_no_remote_means_no_links_not_wrong_ones(self):
        d = self.data(self.page(slug=None))
        self.assertEqual(d["evidence"]["ui"][0]["url"], "")

    def test_a_stale_source_marks_its_box(self):
        os.remove(os.path.join(self.root, "src", "ui.txt"))
        d = self.data(self.page())
        self.assertEqual(d["problems"], ["node `ui`: src/ui.txt does not exist"])
        self.assertEqual(d["cycle"]["ui"]["stale"], d["problems"])
        self.assertEqual(d["cycle"]["api"]["stale"], [])

    def test_an_open_pr_marks_the_boxes_whose_files_it_changes(self):
        prs = [{"number": 7, "title": "faster api", "url": "u", "files": ["src/api.txt"]},
               {"number": 8, "title": "docs", "url": "u", "files": ["README.md"]}]
        c = self.data(self.page(prs=prs))["cycle"]
        self.assertEqual([p["number"] for p in c["api"]["prs"]], [7])
        self.assertEqual([p["number"] for p in c["db"]["prs"]], [7])   # db cites the src folder
        self.assertEqual(c["ui"]["prs"], [])

    def test_commits_after_the_drawing_show_as_drift(self):
        def git(*a):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=self.root, check=True, capture_output=True)
        git("init", "-q")
        git("add", "-A")
        git("commit", "-qm", "drawn")
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root, capture_output=True, text=True).stdout.strip()
        with open(os.path.join(self.root, "src", "api.txt"), "a") as fh:
            fh.write("y\n")
        git("commit", "-qam", "api moved")
        c = self.data(self.page(DIAGRAM.replace("kind: dataflow", "kind: dataflow\ndrawn-at: " + sha)))["cycle"]
        self.assertEqual([x.split(" ", 1)[1] for x in c["api"]["drift"]], ["api moved"])
        self.assertEqual(c["ui"]["drift"], [])

    def test_text_in_the_notes_cannot_pull_the_data_into_the_page(self):
        page = self.page(DIAGRAM.replace("ui[Screen]", 'ui["<img src=x onerror=alert(1)>"]').replace("## Evidence", "See __DATA__ here.\n\n## Evidence"))
        self.assertNotIn("<img src=x", page)
        self.assertIn("See __DATA__ here.", page)
        self.assertEqual(self.data(page)["nodes"][0]["title"], "<img src=x onerror=alert(1)>")

    def test_a_source_outside_the_repo_is_never_read(self):
        secret = os.path.join(os.path.dirname(self.root), "outside-%s.txt" % os.path.basename(self.root))
        with open(secret, "w") as fh:
            fh.write("secret-token\n")
        self.addCleanup(os.remove, secret)
        page = self.page(DIAGRAM.replace("`src/ui.txt`", "`../%s`, `/etc/hostname`" % os.path.basename(secret)))
        self.assertNotIn("secret-token", page)
        self.assertTrue(all(x.get("missing") for x in self.data(page)["evidence"]["ui"]))

    def test_a_drawn_at_that_is_not_a_sha_never_reaches_git(self):
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        out = os.path.join(self.root, "PWNED")
        self.page(DIAGRAM.replace("kind: dataflow", "kind: dataflow\ndrawn-at: --output=" + out))
        self.assertFalse(any(f.startswith("PWNED") for f in os.listdir(self.root)))

    def test_the_page_is_self_contained_and_escapes_its_text(self):
        page = self.page(DIAGRAM.replace("# Build", "# Build <script>x</script>"))
        self.assertNotIn("<script>x</script>", page)
        self.assertNotIn("https://cdn", page)
        self.assertNotIn("<script src", page)
        self.assertEqual(page.count("</script>"), 2)  # data, viewer: nothing inside closes one early


if __name__ == "__main__":
    unittest.main()
