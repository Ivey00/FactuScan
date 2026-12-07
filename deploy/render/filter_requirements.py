"""Keep the existing pins, omitting optional ML/dataframe packages in the free image.

The free profile disables learned confidence; OCR, heuristic confidence and validation
remain available. pytesseract's DICT output does not require optional pandas support.
"""
from pathlib import Path
import sys

EXCLUDED = {"scikit-learn", "scipy", "joblib", "threadpoolctl", "pandas"}


def main(source, destination):
    raw = Path(source).read_bytes()
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    lines = raw.decode(encoding).splitlines()
    selected = [line for line in lines if line.split("==", 1)[0].strip().lower() not in EXCLUDED]
    Path(destination).write_text("\n".join(selected) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:])
