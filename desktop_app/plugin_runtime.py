"""Uruchamianie jawnie zatwierdzonych pluginów w osobnych procesach.

Protokół: JSON na stdin, pojedynczy obiekt JSON na stdout.
To ogranicza skutki awarii, ale nie jest pełnym sandboxem systemowym.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from desktop_app.plugin_manager import PluginError, PluginManager


class PluginRuntime:
    def __init__(self, manager=None, timeout=10):
        self.manager = manager or PluginManager()
        self.timeout = max(1, min(int(timeout), 30))

    def run(self, plugin_id, action="run", payload=None):
        plugin_id = self.manager._validate_id(plugin_id)
        state = self.manager._installed_state()
        settings = state.get(plugin_id)
        if not settings:
            raise PluginError("Plugin nie jest zainstalowany.")
        if not settings.get("enabled"):
            raise PluginError("Najpierw włącz plugin.")
        if not settings.get("execution_approved"):
            raise PluginError("Uruchomienie kodu nie zostało zatwierdzone. Zatwierdź zaufanie do pluginu.")
        package = self.manager.installed_dir / plugin_id
        manifest = self.manager._validate_manifest(
            self.manager._read_json(package / "plugin.json", {}), expected_id=plugin_id
        )
        entrypoint = manifest.get("entrypoint", "main.py")
        if not isinstance(entrypoint, str) or not entrypoint or Path(entrypoint).is_absolute():
            raise PluginError("Nieprawidłowy punkt wejścia pluginu.")
        entry = (package / entrypoint).resolve()
        if package.resolve() not in entry.parents or not entry.is_file() or entry.suffix != ".py":
            raise PluginError("Punkt wejścia musi wskazywać plik .py wewnątrz pakietu.")
        if not isinstance(action, str) or not action or len(action) > 80:
            raise PluginError("Nieprawidłowa nazwa akcji.")
        if payload is None:
            payload = {}
        if not isinstance(payload, dict):
            raise PluginError("Dane wejściowe pluginu muszą być obiektem JSON.")
        try:
            request = json.dumps({
                "api_version": 1, "plugin_id": plugin_id,
                "action": action, "payload": payload,
            }, ensure_ascii=False)
        except (TypeError, ValueError) as error:
            raise PluginError("Dane wejściowe nie są poprawnym JSON-em.") from error
        if len(request.encode("utf-8")) > 64 * 1024:
            raise PluginError("Dane wejściowe przekraczają limit 64 KB.")

        with tempfile.TemporaryDirectory(prefix="robot-plugin-run-") as scratch:
            environment = {
                "PATH": os.defpath,
                "HOME": scratch,
                "TMPDIR": scratch,
                "TEMP": scratch,
                "PYTHONIOENCODING": "utf-8",
            }
            options = {}
            if os.name == "posix":
                try:
                    import resource
                    def limits():
                        resource.setrlimit(resource.RLIMIT_CPU, (3, 3))
                        if hasattr(resource, "RLIMIT_AS"):
                            resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
                        resource.setrlimit(resource.RLIMIT_FSIZE, (5 * 1024 * 1024, 5 * 1024 * 1024))
                        resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
                        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
                    options["preexec_fn"] = limits
                except (ImportError, AttributeError, OSError):
                    pass
            try:
                completed = subprocess.run(
                    [sys.executable, "-I", str(entry)],
                    input=request,
                    text=True,
                    encoding="utf-8",
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    cwd=scratch,
                    env=environment,
                    timeout=self.timeout,
                    check=False,
                    **options,
                )
            except subprocess.TimeoutExpired as error:
                raise PluginError("Plugin przekroczył limit czasu {} s.".format(self.timeout)) from error
            except OSError as error:
                raise PluginError("Nie można uruchomić pluginu: {}".format(error)) from error
        if len(completed.stdout.encode("utf-8")) > 1024 * 1024:
            raise PluginError("Plugin zwrócił zbyt dużą odpowiedź (limit 1 MB).")
        if completed.returncode != 0:
            detail = completed.stderr[-4000:].strip() or "brak szczegółów"
            raise PluginError("Plugin zakończył się kodem {}: {}".format(completed.returncode, detail))
        try:
            result = json.loads(completed.stdout)
        except json.JSONDecodeError as error:
            detail = completed.stderr[-2000:].strip()
            raise PluginError("Plugin zwrócił niepoprawny JSON. {}".format(detail)) from error
        if not isinstance(result, dict):
            raise PluginError("Odpowiedź pluginu musi być obiektem JSON.")
        return {"plugin_id": plugin_id, "result": result, "stderr": completed.stderr[-2000:]}
