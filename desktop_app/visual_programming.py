"""Walidator i symulator prostych bloków programu robota (bez ruchu fizycznego)."""
ALLOWED_BLOCKS = {"start", "wait", "if_distance_below", "set_emotion", "stop"}


def validate_program(program):
    if not isinstance(program, list) or not program or len(program) > 100:
        raise ValueError("Program musi zawierać od 1 do 100 bloków.")
    for index, block in enumerate(program):
        if not isinstance(block, dict) or block.get("type") not in ALLOWED_BLOCKS:
            raise ValueError(f"Nieobsługiwany blok na pozycji {index}.")
        kind = block["type"]
        if kind == "wait" and not 0 <= float(block.get("seconds", -1)) <= 30:
            raise ValueError("Czas oczekiwania musi wynosić 0–30 sekund.")
        if kind == "if_distance_below" and not 1 <= float(block.get("cm", 0)) <= 500:
            raise ValueError("Odległość musi wynosić 1–500 cm.")
        if kind == "set_emotion" and block.get("emotion") not in {
            "neutral", "happy", "sad", "surprised", "angry"
        }:
            raise ValueError("Nieznana emocja.")
    return program


def simulate_program(program, distance_cm=None):
    """Zwraca opis kroków. Nigdy nie wysyła komend do silników."""
    validate_program(program)
    trace = []
    for index, block in enumerate(program):
        kind = block["type"]
        if kind == "if_distance_below":
            outcome = distance_cm is not None and distance_cm < float(block["cm"])
            trace.append({"step": index, "type": kind, "condition": outcome})
        elif kind == "wait":
            trace.append({"step": index, "type": kind, "seconds": float(block["seconds"])})
        elif kind == "set_emotion":
            trace.append({"step": index, "type": kind, "emotion": block["emotion"]})
        else:
            trace.append({"step": index, "type": kind})
    return {"simulation_only": True, "steps": trace}
