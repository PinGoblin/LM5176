"""Every documented example runs: the docstring Examples and the scripts in examples/ (--mock).

Docstring examples run against the simulator. Each reference page says which objects its
examples start from; the same objects are provided here:

| Name | Object |
|---|---|
| `board` | `PowerBoard(en_pin=17)` on a simulated bus, Channel B on at 12 V |
| `i2c` | the simulated bus |
| `dac` | `MCP4725(i2c)` |
| `en` | the simulated EN_B pin |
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

MODULES = ("__init__", "board", "mcp4725", "pins", "bus", "mock")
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
                mock.patch.dict(sys.modules, {"machine": fake_machine(i2c)}):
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
        # A comment after print(...) shows the output: it must appear in what was printed.
        printed = out.getvalue()
        for line in code.splitlines():
            if line.lstrip().startswith("print(") and "#" in line:
                expected = line.split("#", 1)[1].strip()
                self.assertIn(expected, printed, "example comment does not match the output")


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
