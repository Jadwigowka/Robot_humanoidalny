"""Walidator i symulator programów Blockly Robot Studio.

Symulator nie steruje fizycznym robotem. Obsługuje zagnieżdżone warunki,
pętle, emocje, spojrzenie i symulowane pozycje silników.
"""
import math

MAX_NODES = 100
MAX_DEPTH = 8
MAX_REPEAT = 20
MAX_TRACE_STEPS = 2000

ALLOWED_BLOCKS = {
    "start", "wait", "if_distance_below", "repeat", "set_emotion",
    "gaze", "motor_target", "stop",
}
ALLOWED_EMOTIONS = {
    "neutral", "happy", "sad", "surprised", "angry",
    "radosc", "smutek", "zdziwienie", "zlosc", "zauroczenie",
    "strach", "wstret", "wstyd", "zazdrosc", "duma", "ulga",
    "nadzieja", "rozczarowanie", "ekscytacja", "nostalgia",
}


def _number(value, name, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} musi być liczbą.")
    if not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f"{name} musi mieścić się w zakresie {minimum}..{maximum}.")
    return float(value)


def _validate_sequence(program, budget, depth):
    if not isinstance(program, list):
        raise ValueError("Gałąź programu musi być listą bloków.")
    if depth > MAX_DEPTH:
        raise ValueError(f"Program może mieć maksymalnie {MAX_DEPTH} poziomów zagnieżdżenia.")

    validated = []
    for index, block in enumerate(program):
        budget["nodes"] += 1
        if budget["nodes"] > MAX_NODES:
            raise ValueError(f"Program może zawierać maksymalnie {MAX_NODES} bloków.")
        if not isinstance(block, dict) or block.get("type") not in ALLOWED_BLOCKS:
            raise ValueError(f"Nieobsługiwany blok na pozycji {index}.")

        kind = block["type"]
        if kind == "start" and depth != 0:
            raise ValueError("Blok startu może wystąpić wyłącznie na głównym poziomie.")
        if kind in {"start", "stop"}:
            validated.append({"type": kind})
        elif kind == "wait":
            validated.append({
                "type": kind,
                "seconds": _number(block.get("seconds"), "Czas oczekiwania", 0, 30),
            })
        elif kind == "if_distance_below":
            validated.append({
                "type": kind,
                "cm": _number(block.get("cm"), "Odległość", 1, 500),
                "then": _validate_sequence(block.get("then", []), budget, depth + 1),
                "else": _validate_sequence(block.get("else", []), budget, depth + 1),
            })
        elif kind == "repeat":
            times = block.get("times")
            if isinstance(times, bool) or not isinstance(times, int) or not 1 <= times <= MAX_REPEAT:
                raise ValueError(f"Pętla może wykonać od 1 do {MAX_REPEAT} powtórzeń.")
            validated.append({
                "type": kind,
                "times": times,
                "body": _validate_sequence(block.get("body", []), budget, depth + 1),
            })
        elif kind == "set_emotion":
            emotion = block.get("emotion")
            if emotion not in ALLOWED_EMOTIONS:
                raise ValueError("Nieznana emocja.")
            validated.append({"type": kind, "emotion": emotion})
        elif kind == "gaze":
            offset = block.get("offset")
            if isinstance(offset, bool) or not isinstance(offset, int) or not -100 <= offset <= 100:
                raise ValueError("Kierunek spojrzenia musi być liczbą całkowitą od -100 do 100.")
            validated.append({"type": kind, "offset": offset})
        elif kind == "motor_target":
            target, motor, angle = block.get("target"), block.get("motor"), block.get("angle")
            if isinstance(target, bool) or not isinstance(target, int) or target not in (3, 4):
                raise ValueError("Kanał ramienia musi wynosić 3 lub 4.")
            if isinstance(motor, bool) or not isinstance(motor, int) or motor not in (0, 3):
                raise ValueError("Dozwolony silnik to bark (0) lub łokieć (3).")
            validated.append({
                "type": kind, "target": target, "motor": motor,
                "angle": _number(angle, "Kąt silnika", -25, 25),
            })
    return validated


def validate_program(program):
    """Waliduje cały program, łącznie z blokami wewnątrz warunków i pętli."""
    if not isinstance(program, list) or not program:
        raise ValueError("Program musi zawierać co najmniej jeden blok.")
    validated = _validate_sequence(program, {"nodes": 0}, 0)
    if sum(1 for item in validated if item["type"] == "start") != 1:
        raise ValueError("Program musi zawierać dokładnie jeden blok startu na głównym poziomie.")
    if validated[0]["type"] != "start":
        raise ValueError("Pierwszym blokiem programu musi być blok startu.")
    return validated


def simulate_program(program, distance_cm=None):
    """Wykonuje symulację wybranej ścieżki programu i zwraca czytelny ślad."""
    validated = validate_program(program)
    distance = None if distance_cm is None else _number(distance_cm, "Odległość testowa", 0, 500)
    trace = []
    stopped = False

    def execute_sequence(sequence, path=""):
        nonlocal stopped
        for index, block in enumerate(sequence):
            if stopped:
                return
            if len(trace) >= MAX_TRACE_STEPS:
                raise ValueError("Symulacja przekroczyła limit kroków.")
            kind = block["type"]
            location = f"{path}{index}"
            if kind == "if_distance_below":
                condition = distance is not None and distance < block["cm"]
                trace.append({
                    "step": len(trace) + 1, "type": kind, "condition": condition,
                    "distance_cm": distance, "threshold_cm": block["cm"],
                })
                branch = "then" if condition else "else"
                execute_sequence(block[branch], f"{location}.{branch}.")
            elif kind == "repeat":
                trace.append({"step": len(trace) + 1, "type": kind, "times": block["times"]})
                for iteration in range(block["times"]):
                    if stopped:
                        break
                    execute_sequence(block["body"], f"{location}.repeat{iteration + 1}.")
            elif kind == "stop":
                trace.append({"step": len(trace) + 1, "type": kind})
                stopped = True
            else:
                item = {"step": len(trace) + 1, "type": kind}
                if kind == "wait":
                    item["seconds"] = block["seconds"]
                elif kind == "set_emotion":
                    item["emotion"] = block["emotion"]
                elif kind == "gaze":
                    item["offset"] = block["offset"]
                elif kind == "motor_target":
                    item.update({
                        "target": block["target"], "motor": block["motor"],
                        "angle": block["angle"], "simulated_only": True,
                    })
                trace.append(item)

    execute_sequence(validated)
    return {
        "simulation_only": True,
        "executed_steps": len(trace),
        "stopped": stopped,
        "steps": trace,
    }
