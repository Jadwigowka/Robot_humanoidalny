"""Host-side SDK: capability checks and event dispatch for trusted plugins."""
from collections import defaultdict
from threading import RLock

SUPPORTED_CAPABILITIES = {
    "camera.read", "microphone.read", "memory.read", "memory.write",
    "robot.read", "robot.control", "network.access",
}


class PluginPermissionError(PermissionError):
    pass


class EventBus:
    def __init__(self):
        self._handlers = defaultdict(list)
        self._lock = RLock()

    def subscribe(self, event_name, callback):
        if not isinstance(event_name, str) or not event_name or not callable(callback):
            raise ValueError("Nieprawidłowa subskrypcja zdarzenia.")
        with self._lock:
            self._handlers[event_name].append(callback)

    def publish(self, event_name, payload=None):
        with self._lock:
            handlers = tuple(self._handlers.get(event_name, ()))
        results = []
        for handler in handlers:
            results.append(handler(payload or {}))
        return results


class PluginContext:
    """Minimalny kontekst pluginu. Nie udostępnia surowych kluczy ani obiektów urządzeń."""
    def __init__(self, plugin_id, granted, services=None, event_bus=None):
        unknown = set(granted) - SUPPORTED_CAPABILITIES
        if unknown:
            raise ValueError("Nieobsługiwane uprawnienia: " + ", ".join(sorted(unknown)))
        self.plugin_id = str(plugin_id)
        self.granted = frozenset(granted)
        self.services = dict(services or {})
        self.events = event_bus or EventBus()

    def require(self, capability):
        if capability not in self.granted:
            raise PluginPermissionError(f"Plugin {self.plugin_id} nie ma uprawnienia {capability}.")

    def call(self, capability, service_name, *args, **kwargs):
        self.require(capability)
        service = self.services.get(service_name)
        if not callable(service):
            raise RuntimeError(f"Usługa {service_name} nie jest dostępna.")
        return service(*args, **kwargs)
