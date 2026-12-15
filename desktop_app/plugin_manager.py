"""Bezpieczne zarządzanie lokalnymi pakietami pluginów.

W tej wersji Marketplace instaluje pakiety metadanych i dokumentacji.
Kod pluginów nie jest automatycznie importowany ani uruchamiany.
"""
import json
import re
import shutil
from pathlib import Path

PLUGIN_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{1,63}$")
ALLOWED_PERMISSIONS = {
    "camera.read", "microphone.read", "memory.read", "memory.write",
    "robot.read", "robot.control", "network.access",
}
MAX_PACKAGE_FILES = 100
MAX_FILE_SIZE = 2 * 1024 * 1024


class PluginError(ValueError):
    """Błąd walidacji lub operacji pluginu."""


class PluginManager:
    def __init__(self, root=None, marketplace_dir=None):
        self.root = Path(root or Path.home() / ".robot_humanoidalny" / "plugins")
        self.marketplace_dir = Path(
            marketplace_dir or Path(__file__).resolve().parent / "marketplace"
        )
        self.packages_dir = self.marketplace_dir / "packages"
        self.installed_dir = self.root / "installed"
        self.state_path = self.root / "plugin_state.json"
        self.catalog_path = self.marketplace_dir / "catalog.json"
        self.installed_dir.mkdir(parents=True, exist_ok=True)
        if not self.state_path.exists():
            self._save_state({})

    def _read_json(self, path, default):
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return default
        except (OSError, json.JSONDecodeError) as error:
            raise PluginError(f"Nie można odczytać {path.name}: {error}") from error

    def _save_state(self, state):
        self.root.mkdir(parents=True, exist_ok=True)
        temporary = self.state_path.with_suffix(".tmp")
        temporary.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self.state_path)

    @staticmethod
    def _validate_id(plugin_id):
        if not isinstance(plugin_id, str) or not PLUGIN_ID.fullmatch(plugin_id):
            raise PluginError("Nieprawidłowy identyfikator pluginu.")
        return plugin_id

    @staticmethod
    def _validate_manifest(manifest, expected_id=None):
        required = ("id", "name", "version", "description", "category", "permissions")
        if not isinstance(manifest, dict) or any(key not in manifest for key in required):
            raise PluginError("Manifest pluginu nie zawiera wymaganych pól.")
        plugin_id = PluginManager._validate_id(manifest["id"])
        if expected_id and plugin_id != expected_id:
            raise PluginError("Identyfikator manifestu nie zgadza się z katalogiem.")
        for field in ("name", "version", "description", "category"):
            if not isinstance(manifest[field], str) or not manifest[field].strip():
                raise PluginError(f"Nieprawidłowe pole manifestu: {field}.")
        permissions = manifest["permissions"]
        if not isinstance(permissions, list) or any(
            not isinstance(permission, str) or permission not in ALLOWED_PERMISSIONS
            for permission in permissions
        ):
            raise PluginError("Plugin deklaruje nieobsługiwane uprawnienia.")
        return manifest

    def _catalog(self):
        catalog = self._read_json(self.catalog_path, {"plugins": []})
        if not isinstance(catalog, dict) or not isinstance(catalog.get("plugins"), list):
            raise PluginError("Nieprawidłowy katalog Marketplace.")
        result, seen = [], set()
        for item in catalog["plugins"]:
            manifest = self._validate_manifest(item)
            if manifest["id"] in seen:
                raise PluginError("Katalog zawiera powtórzony identyfikator pluginu.")
            seen.add(manifest["id"])
            result.append(manifest)
        return result

    def _installed_state(self):
        state = self._read_json(self.state_path, {})
        if not isinstance(state, dict):
            raise PluginError("Nieprawidłowy stan zainstalowanych pluginów.")
        return state

    def marketplace(self, query="", category=""):
        query, category = str(query).strip().casefold(), str(category).strip().casefold()
        state, results = self._installed_state(), []
        for manifest in self._catalog():
            haystack = " ".join(
                str(manifest.get(key, "")) for key in ("id", "name", "description", "category")
            ).casefold()
            if query and query not in haystack:
                continue
            if category and manifest["category"].casefold() != category:
                continue
            item = dict(manifest)
            item["installed"] = manifest["id"] in state
            item["enabled"] = bool(state.get(manifest["id"], {}).get("enabled", False))
            results.append(item)
        return results

    def list_installed(self):
        state, results = self._installed_state(), []
        for plugin_id, settings in sorted(state.items()):
            self._validate_id(plugin_id)
            manifest_path = self.installed_dir / plugin_id / "plugin.json"
            if not manifest_path.is_file():
                continue
            manifest = self._validate_manifest(
                self._read_json(manifest_path, {}), expected_id=plugin_id
            )
            item = dict(manifest)
            item["enabled"] = bool(settings.get("enabled", False))
            item["granted_permissions"] = list(settings.get("granted_permissions", []))
            results.append(item)
        return results

    def _validate_package(self, source, plugin_id):
        if source.is_symlink() or not source.is_dir():
            raise PluginError("Pakiet pluginu nie jest prawidłowym katalogiem.")
        manifest_path = source / "plugin.json"
        if manifest_path.is_symlink() or not manifest_path.is_file():
            raise PluginError("Pakiet nie zawiera plugin.json.")
        manifest = self._validate_manifest(
            self._read_json(manifest_path, {}), expected_id=plugin_id
        )
        files = list(source.rglob("*"))
        regular_files = [path for path in files if path.is_file()]
        if len(regular_files) > MAX_PACKAGE_FILES:
            raise PluginError("Pakiet zawiera zbyt wiele plików.")
        for path in files:
            if path.is_symlink():
                raise PluginError("Pakiety nie mogą zawierać dowiązań symbolicznych.")
        if any(path.stat().st_size > MAX_FILE_SIZE for path in regular_files):
            raise PluginError("Plik w pakiecie przekracza limit 2 MB.")
        return manifest

    def install(self, plugin_id):
        plugin_id = self._validate_id(plugin_id)
        if plugin_id not in {item["id"] for item in self._catalog()}:
            raise PluginError("Plugin nie znajduje się w lokalnym katalogu Marketplace.")
        source = self.packages_dir / plugin_id
        manifest = self._validate_package(source, plugin_id)
        destination = self.installed_dir / plugin_id
        if destination.exists():
            raise PluginError("Plugin jest już zainstalowany.")
        shutil.copytree(source, destination)
        state = self._installed_state()
        state[plugin_id] = {"enabled": False, "granted_permissions": []}
        self._save_state(state)
        return manifest

    def enable(self, plugin_id, granted_permissions=None):
        plugin_id = self._validate_id(plugin_id)
        state = self._installed_state()
        if plugin_id not in state:
            raise PluginError("Plugin nie jest zainstalowany.")
        manifest = self._validate_manifest(
            self._read_json(self.installed_dir / plugin_id / "plugin.json", {}),
            expected_id=plugin_id,
        )
        granted = granted_permissions or []
        if not isinstance(granted, list) or any(
            not isinstance(permission, str) or permission not in ALLOWED_PERMISSIONS
            for permission in granted
        ):
            raise PluginError("Nieprawidłowa lista przyznanych uprawnień.")
        missing = set(manifest["permissions"]) - set(granted)
        if missing:
            raise PluginError("Brak zgody na wymagane uprawnienia: " + ", ".join(sorted(missing)))
        state[plugin_id] = {"enabled": True, "granted_permissions": sorted(set(granted))}
        self._save_state(state)
        return {
            "id": plugin_id, "enabled": True,
            "granted_permissions": state[plugin_id]["granted_permissions"],
        }

    def disable(self, plugin_id):
        plugin_id = self._validate_id(plugin_id)
        state = self._installed_state()
        if plugin_id not in state:
            raise PluginError("Plugin nie jest zainstalowany.")
        state[plugin_id]["enabled"] = False
        self._save_state(state)
        return {"id": plugin_id, "enabled": False}

    def uninstall(self, plugin_id):
        plugin_id = self._validate_id(plugin_id)
        state = self._installed_state()
        if plugin_id not in state:
            raise PluginError("Plugin nie jest zainstalowany.")
        destination = self.installed_dir / plugin_id
        if destination.is_symlink():
            raise PluginError("Odmowa usunięcia niebezpiecznego dowiązania.")
        shutil.rmtree(destination, ignore_errors=False)
        del state[plugin_id]
        self._save_state(state)
        return {"id": plugin_id, "uninstalled": True}
