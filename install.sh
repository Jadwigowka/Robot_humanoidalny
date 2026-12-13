#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

installed_any=false

if [[ -f requirements.txt ]]; then
	python3 -m pip install -r requirements.txt
	installed_any=true
fi

if [[ -f pyproject.toml || -f setup.py ]]; then
	python3 -m pip install .
	installed_any=true
fi

if [[ -f package.json ]]; then
	if ! command -v npm >/dev/null 2>&1; then
		echo "Błąd: wymagany jest Node.js i npm." >&2
		exit 1
	fi
	if [[ -f package-lock.json ]]; then
		npm ci
	else
		npm install
	fi
	installed_any=true
fi

if [[ -f package.xml ]]; then
	if ! command -v rosdep >/dev/null 2>&1; then
		echo "Błąd: znaleziono package.xml, ale rosdep nie jest dostępny. Zainstaluj ROS i rosdep." >&2
		exit 1
	fi
	rosdep install --from-paths . --ignore-src -r -y
	installed_any=true
fi

if [[ "$installed_any" == false ]]; then
	echo "Nie znaleziono requirements.txt, pyproject.toml, setup.py, package.json ani package.xml."
	echo "Dodaj plik z zależnościami projektu i uruchom skrypt ponownie."
	exit 1
fi

echo "Instalacja zależności zakończona."
