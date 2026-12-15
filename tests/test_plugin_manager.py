import json
from pathlib import Path

import pytest

from desktop_app.plugin_manager import PluginError, PluginManager


def make_manager(tmp_path):
    root = Path(tmp_path) / "runtime"
    marketplace = root / "marketplace"
    package = marketplace / "packages" / "test-plugin"
    package.mkdir(parents=True)
    manifest = {
        "id": "test-plugin",
        "name": "Test plugin",
        "version": "1.0.0",
        "description": "Plugin używany w testach.",
        "category": "Narzędzia",
        "permissions": ["robot.read"],
    }
    (package / "plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
    (marketplace / "catalog.json").write_text(
        json.dumps({"plugins": [manifest]}), encoding="utf-8"
    )
    return PluginManager(root, marketplace_dir=marketplace)


def test_install_and_enable_requires_permission(tmp_path):
    manager = make_manager(tmp_path)
    manager.install("test-plugin")
    with pytest.raises(PluginError, match="Brak zgody"):
        manager.enable("test-plugin", [])
    result = manager.enable("test-plugin", ["robot.read"])
    assert result["enabled"] is True
    assert manager.list_installed()[0]["granted_permissions"] == ["robot.read"]


def test_disable_and_uninstall(tmp_path):
    manager = make_manager(tmp_path)
    manager.install("test-plugin")
    manager.enable("test-plugin", ["robot.read"])
    manager.disable("test-plugin")
    assert manager.list_installed()[0]["enabled"] is False
    manager.uninstall("test-plugin")
    assert manager.list_installed() == []


def test_unknown_plugin_cannot_be_installed(tmp_path):
    manager = make_manager(tmp_path)
    with pytest.raises(PluginError, match="lokalnym katalogu"):
        manager.install("not-listed")


def test_symlink_in_package_is_rejected(tmp_path):
    manager = make_manager(tmp_path)
    package = manager.packages_dir / "test-plugin"
    (package / "linked").symlink_to(package / "plugin.json")
    with pytest.raises(PluginError, match="dowiązań"):
        manager.install("test-plugin")


def test_install_plugin_from_github(tmp_path, monkeypatch):
    manager = PluginManager(tmp_path / "runtime", marketplace_dir=tmp_path / "empty-marketplace")
    manifest = {
        "id": "github-demo",
        "name": "GitHub demo",
        "version": "1.0.0",
        "description": "Plugin pobierany z GitHuba.",
        "category": "Narzędzia",
        "permissions": ["robot.read"],
    }
    tree = {
        "truncated": False,
        "tree": [
            {"path": "plugin.json", "type": "blob", "size": len(json.dumps(manifest))},
            {"path": "plugin.py", "type": "blob", "size": 20},
        ],
    }

    class FakeResponse:
        def __init__(self, content):
            self.content = content

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, limit=-1):
            return self.content[:limit]

    def fake_urlopen(request, timeout=15):
        url = request.full_url
        if "/git/trees/" in url:
            return FakeResponse(json.dumps(tree).encode("utf-8"))
        if url.endswith("/plugin.json"):
            return FakeResponse(json.dumps(manifest).encode("utf-8"))
        if url.endswith("/plugin.py"):
            return FakeResponse(b"# code is not executed\n")
        raise AssertionError("Unexpected URL: " + url)

    monkeypatch.setattr("desktop_app.plugin_manager.urllib.request.urlopen", fake_urlopen)
    installed = manager.install_from_github("test-owner/test-repo", "main")
    assert installed["id"] == "github-demo"
    assert manager.list_installed()[0]["enabled"] is False
    assert (manager.installed_dir / "github-demo" / "plugin.py").is_file()


def test_github_repository_format_is_validated(tmp_path):
    manager = PluginManager(tmp_path / "runtime", marketplace_dir=tmp_path / "empty-marketplace")
    with pytest.raises(PluginError, match="format"):
        manager.install_from_github("../other/repo")
