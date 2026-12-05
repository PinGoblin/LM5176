"""Package the Arduino library as a ZIP for "Sketch > Include Library > Add .ZIP Library".

    python3 tools/build_arduino_zip.py [output folder]     default: docs/downloads

The ZIP holds one folder, PinGoblin_LM5176, as the Arduino IDE expects. The docs build
runs this so the download on the documentation site always matches the repository.
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "arduino", "PinGoblin_LM5176")
NAME = "PinGoblin_LM5176-arduino.zip"


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "downloads")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, NAME)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, _, files in sorted(os.walk(LIB)):
            for f in sorted(files):
                full = os.path.join(folder, f)
                z.write(full, os.path.join("PinGoblin_LM5176", os.path.relpath(full, LIB)))
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
