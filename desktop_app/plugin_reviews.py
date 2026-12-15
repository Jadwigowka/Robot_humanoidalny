"""Lokalne oceny pluginów; nie są publikowane w globalnym Marketplace."""
import json
from pathlib import Path
from threading import RLock


class PluginReviews:
    def __init__(self, path=None):
        self.path = Path(path or Path.home() / ".robot_humanoidalny" / "plugin_reviews.json")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = RLock()
        try:
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            self.data = {}

    def rate(self, plugin_id, rating, review=""):
        if not isinstance(plugin_id, str) or not plugin_id.strip() or len(plugin_id) > 64:
            raise ValueError("Nieprawidłowy identyfikator pluginu.")
        if isinstance(rating, bool) or not isinstance(rating, int) or not 1 <= rating <= 5:
            raise ValueError("Ocena musi być liczbą całkowitą od 1 do 5.")
        if not isinstance(review, str) or len(review) > 1000:
            raise ValueError("Recenzja może mieć maksymalnie 1000 znaków.")
        with self.lock:
            self.data[plugin_id] = {"rating": rating, "review": review.strip()}
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
            temporary.replace(self.path)
        return self.summary(plugin_id)

    def summary(self, plugin_id):
        item = self.data.get(plugin_id)
        return {"plugin_id": plugin_id, "rating": item["rating"] if item else None,
                "review": item["review"] if item else "", "scope": "local"}
