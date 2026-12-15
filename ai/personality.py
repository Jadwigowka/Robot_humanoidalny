"""Profile osobowości AI i bezpieczne reguły inicjowania rozmowy."""
import json
from pathlib import Path
from threading import RLock

PROFILES = {
    "neutral": "Mów rzeczowo, spokojnie i naturalnie. Nie udawaj emocji.",
    "friendly": "Mów przyjaźnie i swobodnie, ale bez przesadnego entuzjazmu.",
    "curious": "Zadawaj krótkie pytania, gdy pomagają lepiej zrozumieć sytuację.",
    "formal": "Używaj precyzyjnego, formalnego języka.",
    "playful": "Dopuszczaj lekki humor, ale nie kosztem jasności i bezpieczeństwa.",
}


class PersonalityManager:
    def __init__(self, path=None):
        self.path = Path(path or Path.home() / ".robot_humanoidalny" / "personality.json")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = RLock()
        self.settings = self._load()

    def _load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            data = {}
        except (OSError, json.JSONDecodeError):
            data = {}
        profile = data.get("profile", "neutral")
        return {
            "profile": profile if profile in PROFILES else "neutral",
            "proactive_enabled": bool(data.get("proactive_enabled", False)),
            "quiet_hours": data.get("quiet_hours", [22, 8]),
        }

    def _save(self):
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.settings, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self.path)

    def set_profile(self, profile):
        if profile not in PROFILES:
            raise ValueError("Nieznany profil osobowości.")
        with self.lock:
            self.settings["profile"] = profile
            self._save()
        return self.status()

    def set_proactive(self, enabled):
        if not isinstance(enabled, bool):
            raise ValueError("Ustawienie musi być logiczne.")
        with self.lock:
            self.settings["proactive_enabled"] = enabled
            self._save()
        return self.status()

    def prompt(self):
        return PROFILES[self.settings["profile"]]

    def may_initiate(self, hour, idle_seconds, cooldown_elapsed):
        """Inicjowanie jest domyślnie wyłączone i respektuje ciszę nocną."""
        if not self.settings["proactive_enabled"] or idle_seconds < 300 or not cooldown_elapsed:
            return False
        start, end = self.settings["quiet_hours"]
        quiet = (hour >= start or hour < end) if start > end else (start <= hour < end)
        return not quiet

    def status(self):
        return {**self.settings, "profiles": sorted(PROFILES)}
