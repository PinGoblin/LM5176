#!/bin/sh
# Compile pingoblin_lm5176 to .mpy and zip it.
#
#   tools/build_mpy.sh <path-to-mpy-cross>
#
# Output: build/mpy/pingoblin_lm5176/*.mpy and dist/pingoblin_lm5176-mpy-<version>.zip.
set -eu
MPY_CROSS=${1:?usage: tools/build_mpy.sh <path-to-mpy-cross>}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
VERSION=$(python3 -c "import re;print(re.search(r'^version = \"([^\"]+)\"', open('pyproject.toml').read(), re.M).group(1))")
rm -rf build/mpy dist && mkdir -p build/mpy/pingoblin_lm5176 dist
for f in pingoblin_lm5176/*.py; do
  "$MPY_CROSS" -o "build/mpy/pingoblin_lm5176/$(basename "$f" .py).mpy" "$f"
done
MPY_INFO=$("$MPY_CROSS" --version)
cat > build/mpy/README.txt <<EOT
pingoblin_lm5176 $VERSION, precompiled for MicroPython.

Built with: $MPY_INFO
These files load on MicroPython firmware that uses the same .mpy version
(shown above). Copy the pingoblin_lm5176 folder to the board:

    mpremote cp -r pingoblin_lm5176 :

Documentation: https://pingoblin.github.io/LM5176/
EOT
cp LICENSE build/mpy/LICENSE
(cd build/mpy && python3 -m zipfile -c "$ROOT/dist/pingoblin_lm5176-mpy-$VERSION.zip" pingoblin_lm5176 README.txt LICENSE)
ls -l build/mpy/pingoblin_lm5176 dist
