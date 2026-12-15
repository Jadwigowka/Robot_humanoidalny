import json
from pathlib import Path

import pytest

from desktop_app.plugin_manager import PluginError, PluginManager
from desktop_app.plugin_runtime import PluginRuntime


def make_runtime(tmp_path):
    marketplace = tmp_path / "marketplace"
    package = marketplace / "packages" / "runtime-demo"
    package.mkdir(parents=True)
    manifest = {
        "id": "runtime-demo",
        "name": "Runtime demo",
        "version": "1.0.0",
        "description": "Plugin testowy runtime.",
        "category": "Narzędzia",
        "permissions": [],
        "entrypoint": "main.py",
    }
    (package / "plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
    (package / "main.py").write_text(
        "import json, sys\n"
        "request = json.load(sys.stdin)\n"
        "print(json.dumps({'ok': True, 'action': request['action'], 'payload': request['payload']}))\n",
        encoding="utf-8",
    )
    (marketplace / "catalog.json").write_text(
        json.dumps({"plugins": [manifest]}), encoding="utf-8"
    )
    manager = PluginManager(tmp_path / "runtime", marketplace_dir=marketplace)
    manager.install("runtime-demo")
    return manager, PluginRuntime(manager)


def test_plugin_requires_enable_and_execution_approval(tmp_path):
    manager, runtime = make_runtime(tmp_path)
    with pytest.raises(PluginError, match="włącz plugin"):
        runtime.run("runtime-demo")
    manager.enable("runtime-demo", [])
    with pytest.raises(PluginError, match="nie zostało zatwierdzone"):
        runtime.run("runtime-demo")


def test_approved_plugin_executes_and_returns_json(tmp_path):
    manager, runtime = make_runtime(tmp_path)
    manager.enable("runtime-demo", [])
    manager.approve_execution("runtime-demo", True)
    result = runtime.run("runtime-demo", "greet", {"name": "Robot"})
    assert result["result"] == {
        "ok": True, "action": "greet", "payload": {"name": "Robot"}
    }


def test_plugin_timeout_is_enforced(tmp_path):
    manager, runtime = make_runtime(tmp_path)
    manager.enable("runtime-demo", [])
    manager.approve_execution("runtime-demo", True)
    package = manager.installed_dir / "runtime-demo"
    (package / "main.py").write_text("import time\ntime.sleep(2)\n", encoding="utf-8")
    runtime.timeout = 1
    with pytest.raises(PluginError, match="limit czasu"):
        runtime.run("runtime-demo")


def test_plugin_entrypoint_cannot_escape_package(tmp_path):
    manager, runtime = make_runtime(tmp_path)
    manager.enable("runtime-demo", [])
    manager.approve_execution("runtime-demo", True)
    manifest_path = manager.installed_dir / "runtime-demo" / "plugin.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["entrypoint"] = "../outside.py"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(PluginError, match="ścieżka punktu wejścia"):
        runtime.run("runtime-demo")
