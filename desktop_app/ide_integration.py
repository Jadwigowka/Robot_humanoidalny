"""Bezpieczne serwowanie zbudowanego frontendowego Pybricks Code."""
from pathlib import Path

IDE_BUILD_DIR = Path(__file__).resolve().parent / "pybricks_ide" / "build"
UPSTREAM_COMMIT = "ea9af98d1fd0a842ed76d3a7f83767f363bc1b17"


def ide_status(build_dir=None):
    """Zwraca stan lokalnego bundla bez uruchamiania IDE."""
    root = Path(build_dir) if build_dir is not None else IDE_BUILD_DIR
    return {
        "available": (root / "index.html").is_file(),
        "upstream_commit": UPSTREAM_COMMIT,
    }


def get_ide_asset(request_path, build_dir=None):
    """Rozwiązuje plik IDE, blokując wyjście poza katalog build."""
    root = (Path(build_dir) if build_dir is not None else IDE_BUILD_DIR).resolve()
    if not (root / "index.html").is_file():
        return None

    if request_path in ("/ide", "/ide/"):
        relative = "index.html"
    elif request_path.startswith("/ide/"):
        relative = request_path[len("/ide/"):]
    else:
        raise ValueError("Ścieżka nie należy do IDE.")

    target = (root / relative).resolve()
    if target != root and root not in target.parents:
        raise ValueError("Niedozwolona ścieżka IDE.")
    if target.is_dir():
        target = (target / "index.html").resolve()
    if not target.is_file():
        target = root / "index.html"
    return target
