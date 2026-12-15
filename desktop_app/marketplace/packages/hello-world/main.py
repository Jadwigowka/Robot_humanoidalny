"""Przykładowy plugin Robot Studio.

Odbiera jeden obiekt JSON ze stdin i zwraca jeden obiekt JSON na stdout.
Logi diagnostyczne wysyłaj na stderr, nie na stdout.
"""
import json
import sys


def main():
    request = json.load(sys.stdin)
    payload = request.get("payload", {})
    name = str(payload.get("name", "Robot Studio"))[:100]
    action = request.get("action", "run")

    if action == "run":
        result = {"message": "Witaj, {}!".format(name), "plugin": request.get("plugin_id")}
    elif action == "reverse":
        result = {"reversed": name[::-1]}
    else:
        result = {"error": "Nieznana akcja: {}".format(action)}

    print(json.dumps({"ok": True, "result": result}, ensure_ascii=False))


if __name__ == "__main__":
    main()
