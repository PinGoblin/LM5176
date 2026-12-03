"""Check that the version and the MicroPython file list agree everywhere.

    python3 tools/check_packaging.py [tag]

Checks that pyproject.toml, pingoblin_lm5176.__version__ and micropython/package.json share
one version (and match the Git tag, for example v0.1.0, if one is given), and that
package.json lists every module of the package.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = "pingoblin_lm5176"


def _read(*parts):
    with open(os.path.join(ROOT, *parts)) as f:
        return f.read()


def main():
    errors = []
    py = re.search(r'^version = "([^"]+)"', _read("pyproject.toml"), re.M).group(1)
    init = re.search(r'^__version__ = "([^"]+)"', _read(PKG, "__init__.py"), re.M).group(1)
    pkg = json.loads(_read("micropython", "package.json"))
    versions = {"pyproject.toml": py, PKG + "/__init__.py": init, "micropython/package.json": pkg["version"]}
    if len(sys.argv) > 1:
        versions["git tag"] = sys.argv[1].lstrip("v")
    if len(set(versions.values())) != 1:
        errors.append("versions differ: " + ", ".join("%s %s" % kv for kv in versions.items()))

    modules = {f for f in os.listdir(os.path.join(ROOT, PKG)) if f.endswith(".py")}
    listed = {dest.split("/")[-1] for dest, _ in pkg["urls"]}
    if listed != modules:
        errors.append("package.json lists %s, expected %s" % (sorted(listed), sorted(modules)))
    for dest, src in pkg["urls"]:
        if not src.endswith("/" + dest):
            errors.append("package.json: %s does not match %s" % (dest, src))

    for e in errors:
        print(e)
    if not errors:
        print("packaging OK, version", py)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
