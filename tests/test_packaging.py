"""Packaging and portability checks that need no hardware.

- one version everywhere, and the MicroPython file list is complete;
- every public module has an API reference page;
- the modules import nothing CPython-only at module level (they all ship to MicroPython);
- generated documentation is up to date.
"""

import ast
import contextlib
import importlib.util
import io
import os
import re
import sys
import unittest
from unittest import mock

import helpers

PKG = os.path.join(helpers.ROOT, "pingoblin_lm5176")
MODULES = sorted(f[:-3] for f in os.listdir(PKG) if f.endswith(".py"))
MP_MODULE_IMPORTS = {"sys", "time", "json", "micropython"}   # all exist on MicroPython


def _load_tool(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(helpers.ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run_tool(name, *argv):
    tool = _load_tool(name)
    out = io.StringIO()
    with contextlib.redirect_stdout(out), mock.patch.object(sys, "argv", [name + ".py"] + list(argv)):
        return tool.main(), out.getvalue()


class PackagingTests(unittest.TestCase):
    def test_versions_and_file_list(self):
        rc, out = _run_tool("check_packaging")
        self.assertEqual(rc, 0, out)

    def test_tag_must_match(self):
        rc, out = _run_tool("check_packaging", "v9.9.9")
        self.assertEqual(rc, 1)
        self.assertIn("versions differ", out)

    def test_accuracy_page_up_to_date(self):
        rc, out = _run_tool("gen_accuracy_md", "--check")
        self.assertEqual(rc, 0, out)

    def test_adapter_table_up_to_date(self):
        rc, out = _run_tool("gen_adapter_table", "--check")
        self.assertEqual(rc, 0, out)

    def test_adapter_table_values(self):
        tool = _load_tool("gen_adapter_table")
        # input voltages are 5 % below the adapter's rating
        self.assertEqual(tool.max_current(22.8, 10, 30), (5.0, False))      # full performance
        amps, peak = tool.max_current(11.4, 8.33, 30)
        self.assertTrue(peak)                                               # board limit, not adapter
        self.assertAlmostEqual(tool.max_current(11.4, 5, 12)[0], 3.8, delta=0.05)
        # 1 Channel board: no second output to supply
        self.assertAlmostEqual(tool.max_current(11.4, 5, 12, 0)[0], 4.3, delta=0.05)
        self.assertEqual(tool.max_current(23, 10, 30, 0), (5.0, False))     # battery, full performance
        self.assertTrue(tool.max_current(21, 10, 30, 0)[1])                 # low battery: board limit

    def test_every_public_module_has_a_reference_page(self):
        pages = os.path.join(helpers.ROOT, "docs", "api", "reference")
        text = ""
        for f in os.listdir(pages):
            with open(os.path.join(pages, f)) as fh:
                text += fh.read()
        for m in MODULES:
            if m.startswith("_"):
                continue
            with self.subTest(module=m):
                self.assertIn("::: pingoblin_lm5176.%s" % m, text)

    def test_module_level_imports_exist_on_micropython(self):
        for m in MODULES:
            with open(os.path.join(PKG, m + ".py")) as f:
                tree = ast.parse(f.read())
            for node in tree.body:
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    names = [node.module]
                else:
                    continue
                for n in names:
                    with self.subTest(module=m, imports=n):
                        self.assertIn(n.split(".")[0], MP_MODULE_IMPORTS)

    def test_library_text_names_no_channel(self):
        # The libraries and API pages serve every board variant: "output channel" and "enable pin",
        # never the names printed on one board.
        named = re.compile(r"\b(Channel|Ch) ?[A-Z]\b|\bEN_[A-Z]\b")
        paths = [os.path.join(PKG, m + ".py") for m in MODULES]
        for top in ("arduino/PinGoblin_LM5176", "docs/api", "examples"):
            for folder, _, files in os.walk(os.path.join(helpers.ROOT, top)):
                paths += [os.path.join(folder, f) for f in files if not f.endswith((".png", ".svg"))]
        allowed = os.path.join(helpers.ROOT, "docs", "api", "index.md")    # says what the board markings are
        for path in paths:
            if path == allowed:
                continue
            with open(path, encoding="utf-8") as f:
                for n, line in enumerate(f, 1):
                    if named.search(line):
                        self.fail("%s:%d names a channel: %s" % (os.path.relpath(path, helpers.ROOT), n, line.strip()))

    def test_manuals_use_their_own_boards_names(self):
        # Each manual names only what is printed on its own board.
        wrong = {"guide-1ch": r"\bChannel [AB]\b|\bCh[AB]\b|\bEN_B\b|DC jack|\bJ4 pin|\badapter",
                 "guide": r"\bEN_A\b"}
        docs = os.path.join(helpers.ROOT, "docs")
        for folder, pattern in wrong.items():
            for name in sorted(os.listdir(os.path.join(docs, folder))):
                with open(os.path.join(docs, folder, name), encoding="utf-8") as f:
                    for n, line in enumerate(f, 1):
                        if re.search(pattern, line.replace("adapter-table", "")):
                            self.fail("docs/%s/%s:%d: %s" % (folder, name, n, line.strip()))
        self.assertEqual(sorted(os.listdir(os.path.join(docs, "guide-1ch"))),
                         sorted(os.listdir(os.path.join(docs, "guide"))))

    def test_no_annotations_or_fstrings(self):
        # Keeps the code portable to older MicroPython builds, matching the other PinGoblin libraries.
        for m in MODULES:
            with open(os.path.join(PKG, m + ".py")) as f:
                tree = ast.parse(f.read())
            for node in ast.walk(tree):
                with self.subTest(module=m, line=getattr(node, "lineno", 0)):
                    self.assertNotIsInstance(node, (ast.JoinedStr, ast.AnnAssign))
                    if isinstance(node, (ast.FunctionDef,)):
                        self.assertIsNone(node.returns)
                        self.assertTrue(all(a.annotation is None for a in node.args.args))


if __name__ == "__main__":
    unittest.main()
