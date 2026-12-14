#!/usr/bin/env python3
"""Liczy linie w plikach źródłowych repozytorium."""

import argparse
from pathlib import Path

CODE_EXTENSIONS = {
    ".py", ".pyw", ".js", ".jsx", ".ts", ".tsx", ".java", ".c", ".h",
    ".cpp", ".hpp", ".cs", ".go", ".rs", ".sh", ".ps1", ".lua", ".rb",
    ".php", ".html", ".css", ".scss", ".sql", ".json", ".yaml", ".yml",
}
EXCLUDED_DIRS = {
    ".git", ".venv", "venv", "__pycache__", "node_modules",
    ".idea", ".pytest_cache", "build", "dist",
}


def main():
    parser = argparse.ArgumentParser(description="Policz linie kodu w repozytorium.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
    )
    args = parser.parse_args()
    root = args.root.resolve()

    totals = {"files": 0, "lines": 0, "nonempty": 0, "blank": 0}
    rows = []

    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in CODE_EXTENSIONS:
            continue
        relative = path.relative_to(root)
        if any(part in EXCLUDED_DIRS for part in relative.parts):
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue

        lines = content.splitlines()
        total = len(lines)
        nonempty = sum(bool(line.strip()) for line in lines)
        blank = total - nonempty
        rows.append((relative.as_posix(), total, nonempty, blank))
        totals["files"] += 1
        totals["lines"] += total
        totals["nonempty"] += nonempty
        totals["blank"] += blank

    print("LINIE KODU — PODSUMOWANIE")
    print(f"Pliki:             {totals['files']}")
    print(f"Wszystkie linie:   {totals['lines']}")
    print(f"Niepuste linie:    {totals['nonempty']}")
    print(f"Puste linie:       {totals['blank']}")
    print()
    print(f"{'PLIK':55} {'RAZEM':>8} {'KOD/TEKST':>10} {'PUSTE':>8}")
    for name, total, nonempty, blank in rows:
        print(f"{name:55} {total:8} {nonempty:10} {blank:8}")


if __name__ == "__main__":
    main()
