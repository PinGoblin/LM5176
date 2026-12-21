"""Every documented example runs: the docstring Examples and the scripts in examples/ (--mock).

Docstring examples run against the simulator. Each reference page says which objects its
examples start from; the same objects are provided here:

| Name | Object |
|---|---|
| `board` | `PowerBoard(en_pin=17)` on a simulated bus, the output channel on at 12 V |
| `i2c` | the simulated bus |
| `dac` | `MCP4725(i2c)` |
| `en` | the simulated enable pin |
| `chip` | the simulated MCP4725 |
| `out` | `OutputPin(17)` |

`PowerBoard()` without `i2c` opens the simulated bus, a GPIO number gives a simulated pin,
and `machine.I2C` / `machine.Pin` exist, so the Raspberry Pi and MicroPython examples run
unchanged.
"""

import ast
import contextlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

import helpers
from helpers import BoardTestCase
import pingoblin_lm5176
from pingoblin_lm5176 import board as board_mod, pins as pins_mod
from pingoblin_lm5176.mock import MockAW9523, MockI2C, MockPin
from pingoblin_lm5176 import MCP4725, OutputPin

MODULES = ("__init__", "board", "mcp4725", "pins", "bus", "mock", "calibration", "display", "diagnose")
BLOCK = re.compile(r"```python\n(.*?)```", re.S)


def _dedent(code):
    lines = code.splitlines()
    pad = min((len(x) - len(x.lstrip()) for x in lines if x.strip()), default=0)
    return "\n".join(x[pad:] for x in lines) + "\n"


def docstring_examples():
    """Yield (name, code) for every ```python block in a docstring Example section."""
    for mod in MODULES:
        path = os.path.join(helpers.ROOT, "pingoblin_lm5176", mod + ".py")
        with open(path) as f:
            tree = ast.parse(f.read())
        nodes = [tree] + [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
        for node in nodes:
            doc = ast.get_docstring(node) or ""
            if "Example" not in doc:
                continue
            section = doc[doc.index("Example"):]
            for i, code in enumerate(BLOCK.findall(section)):
                yield "%s.%s[%d]" % (mod, getattr(node, "name", "<module>"), i), _dedent(code)


def print_comments(code):
    """The comment showing each print's output: on the print line, or on the comment lines that
    follow it. Yields None for a print without one."""
    lines = code.splitlines()
    for i, line in enumerate(lines):
        if "print(" not in line:
            continue
        tail = line.split("print(", 1)[1]
        parts = [tail.split("#", 1)[1].strip()] if "#" in tail else []
        j = i + 1
        while j < len(lines) and lines[j].lstrip().startswith("#"):
            parts.append(lines[j].lstrip()[1:].strip())
            j += 1
        yield " ".join(parts) if parts else None


def doc_page_examples():
    """Yield (name, code) for every ```python block in the documentation pages."""
    docs = os.path.join(helpers.ROOT, "docs")
    for folder, _, files in os.walk(docs):
        for f in sorted(files):
            if f.endswith(".md"):
                path = os.path.join(folder, f)
                with open(path) as fh:
                    text = fh.read()
                for i, code in enumerate(re.findall(r"```python\n(.*?)```", text, re.S)):
                    yield "%s[%d]" % (os.path.relpath(path, docs), i), _dedent(code)


def meter(prompt=""):
    """Answers for interactive examples: confirm, read the set voltage exactly, then finish."""
    p = prompt.lower()
    if "only the meter" in p or "y/n" in p:
        return "y"
    if "add" in p or "done" in p:
        return "d"
    m = re.search(r"(\d+(?:\.\d+)?) ?v", p)
    return m.group(1) if m else ""


def fake_machine(i2c):
    m = types.ModuleType("machine")
    m.I2C = lambda *a, **k: i2c

    class Pin:
        OUT = 1

        def __init__(self, n, mode=None, value=0):
            self.n = n

        def on(self):
            pass

        def off(self):
            pass
    m.Pin = Pin
    return m


class DocstringExampleTests(BoardTestCase):
    def test_every_example_runs(self):
        examples = list(docstring_examples())
        self.assertGreater(len(examples), 30)
        for name, code in examples:
            with self.subTest(example=name):
                self._run(code)

    def _run(self, code):
        i2c = MockI2C()
        en = MockPin()
        i2c.devices[0x5A] = MockAW9523(rst=en)
        with mock.patch.object(board_mod, "open_bus", return_value=i2c), \
                mock.patch.object(pingoblin_lm5176, "open_bus", return_value=i2c), \
                mock.patch.object(pingoblin_lm5176, "LinuxI2C", return_value=i2c), \
                mock.patch.object(pins_mod, "_make_gpio", return_value=en), \
                mock.patch.object(board_mod, "default_state_file", return_value=self.state), \
                mock.patch("pingoblin_lm5176.mcp4725.sleep_ms"), \
                mock.patch.dict(sys.modules, {"machine": fake_machine(i2c)}), \
                mock.patch("builtins.input", side_effect=meter):
            board = pingoblin_lm5176.PowerBoard(en_pin=17)
            board.enable(12.0)
            ns = {"board": board, "i2c": i2c, "dac": MCP4725(i2c), "en": en, "chip": i2c.dac,
                  "out": OutputPin(MockPin())}
            out = io.StringIO()
            try:
                with contextlib.redirect_stdout(out):
                    exec(compile(code, "<example>", "exec"), ns)
            finally:
                for obj in list(ns.values()) + [board]:
                    if isinstance(obj, pingoblin_lm5176.PowerBoard):
                        obj.close()
        # The comment after print(...) shows the output: it must appear in what was printed,
        # except a comment containing "e.g." (output that varies, or appears only on a fault).
        printed = " ".join(out.getvalue().split())
        for expected in print_comments(code):
            if expected is None or "e.g." in expected:
                continue
            if ": " in expected and " ".join(expected.split()) not in printed and "..." not in expected:
                expected = expected.split(": ", 1)[0]       # "output: explanation"
            pos = 0
            for part in expected.split("..."):
                part = part.strip()
                found = printed.find(part, pos)
                self.assertGreaterEqual(found, 0, "example comment %r does not match the output %r"
                                        % (expected, printed))
                pos = found + len(part)


class PrintCommentTests(unittest.TestCase):
    """Every print() in a Python example is followed by a comment showing what it prints."""

    def test_every_print_has_its_output(self):
        examples = list(docstring_examples()) + list(doc_page_examples())
        for name, code in examples:
            for i, comment in enumerate(print_comments(code)):
                with self.subTest(example=name, print=i):
                    self.assertTrue(comment, "print() without a comment showing its output")


class ExampleScriptTests(unittest.TestCase):
    def test_scripts_run_with_mock(self):
        folder = os.path.join(helpers.ROOT, "examples")
        scripts = sorted(f for f in os.listdir(folder) if f.endswith(".py") and not f.startswith("micropython"))
        self.assertTrue(scripts)
        tmp = tempfile.mkdtemp(prefix="lm5176_examples_")
        self.addCleanup(shutil.rmtree, tmp, True)
        env = dict(os.environ, PYTHONPATH=helpers.ROOT, XDG_STATE_HOME=tmp)
        for name in scripts:
            with self.subTest(script=name):
                r = subprocess.run([sys.executable, os.path.join(folder, name), "--mock"], env=env,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
                self.assertEqual(r.returncode, 0, r.stderr.decode())


if __name__ == "__main__":
    unittest.main()
