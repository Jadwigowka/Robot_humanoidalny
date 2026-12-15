"""Buduje oficjalny Pybricks Code pod ścieżką /ide/ Robot Studio."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDE_DIR = ROOT / "desktop_app" / "pybricks_ide"
YARN_JS = IDE_DIR / ".yarn" / "releases" / "yarn-3.3.0.cjs"


def main():
    if not (IDE_DIR / "package.json").is_file():
        raise SystemExit(
            "Brak submodułu Pybricks Code. Uruchom: "
            "git submodule update --init --recursive"
        )
    node = shutil.which("node")
    if not node:
        raise SystemExit("Nie znaleziono Node.js. Zainstaluj Node.js 20 lub nowszy.")
    if not YARN_JS.is_file():
        raise SystemExit("Brak przypiętego Yarn 3.3.0 w submodule Pybricks Code.")

    env = os.environ.copy()
    env["PUBLIC_URL"] = "/ide"
    env["REACT_APP_NAME"] = "Robot Studio Python IDE"

    commands = [
        [node, str(YARN_JS), "install", "--immutable"],
        [node, str(YARN_JS), "build"],
    ]
    for command in commands:
        subprocess.run(command, cwd=IDE_DIR, env=env, check=True)

    bundle = IDE_DIR / "build" / "index.html"
    if not bundle.is_file() or bundle.stat().st_size == 0:
        raise SystemExit("Kompilacja zakończyła się bez poprawnego build/index.html.")
    print("Pybricks Code zbudowany. Uruchom Robot Studio: python app.py")
    print("IDE: http://127.0.0.1:8765/ide/")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        raise SystemExit(error.returncode) from error
