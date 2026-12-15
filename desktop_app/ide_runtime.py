"""Bezpieczny wykonawca programów Robot Studio.

Nie wykonuje kodu Python. Przyjmuje wyłącznie listę jawnie dozwolonych
operacji, waliduje cały program przed pierwszym działaniem i wymaga
osobnej zgody na ruch silników.
"""
import math
import time

MAX_STEPS = 40
MAX_TOTAL_WAIT = 10.0
MAX_WAIT_PER_STEP = 5.0
MAX_TARGET_ANGLE = 25
ALLOWED_EMOTIONS = {
    "zlosc", "radosc", "smutek", "zdziwienie", "zauroczenie",
    "strach", "wstret", "wstyd", "zazdrosc", "duma", "ulga",
    "nadzieja", "rozczarowanie", "ekscytacja", "nostalgia",
}


def _integer(value, name, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} musi być liczbą całkowitą.")
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} musi mieścić się w zakresie {minimum}..{maximum}.")
    return value


def validate_ide_program(program, physical_approval=False):
    """Waliduje pełny program przed wykonaniem jakiejkolwiek operacji."""
    if not isinstance(program, list) or not 1 <= len(program) <= MAX_STEPS:
        raise ValueError(f"Program musi zawierać od 1 do {MAX_STEPS} operacji.")

    validated = []
    total_wait = 0.0
    has_motor_operation = False

    for index, operation in enumerate(program):
        if not isinstance(operation, dict):
            raise ValueError(f"Operacja {index} musi być obiektem.")
        kind = operation.get("type")

        if kind == "wait":
            seconds = operation.get("seconds")
            if isinstance(seconds, bool) or not isinstance(seconds, (int, float)):
                raise ValueError(f"Czas w operacji {index} musi być liczbą.")
            if not math.isfinite(seconds) or not 0 <= seconds <= MAX_WAIT_PER_STEP:
                raise ValueError(f"Czas pojedynczej pauzy nie może przekraczać {MAX_WAIT_PER_STEP} s.")
            total_wait += seconds
            validated.append({"type": kind, "seconds": float(seconds)})

        elif kind == "emotion":
            emotion = operation.get("emotion")
            if emotion not in ALLOWED_EMOTIONS:
                raise ValueError(f"Nieznana emocja w operacji {index}.")
            validated.append({"type": kind, "emotion": emotion})

        elif kind == "gaze":
            offset = _integer(operation.get("offset"), "Kierunek spojrzenia", -100, 100)
            validated.append({"type": kind, "offset": offset})

        elif kind == "motor_target":
            target = _integer(operation.get("target"), "Kanał huba", 3, 4)
            motor = _integer(operation.get("motor"), "Silnik", 0, 3)
            angle = _integer(operation.get("angle"), "Kąt", -MAX_TARGET_ANGLE, MAX_TARGET_ANGLE)
            if motor not in (0, 3):
                raise ValueError("IDE może pozycjonować wyłącznie bark (0) i łokieć (3).")
            has_motor_operation = True
            validated.append({
                "type": kind, "target": target, "motor": motor, "angle": angle
            })

        elif kind == "stop":
            validated.append({"type": kind})

        else:
            raise ValueError(f"Niedozwolona operacja w kroku {index}: {kind!r}.")

    if total_wait > MAX_TOTAL_WAIT:
        raise ValueError(f"Łączny czas pauz nie może przekraczać {MAX_TOTAL_WAIT} s.")
    if has_motor_operation and physical_approval is not True:
        raise PermissionError("Ruch silników wymaga osobnego, jawnego potwierdzenia.")
    return validated


def execute_ide_program(program, robot, physical_approval=False, sleep=time.sleep):
    """Wykonuje zwalidowane operacje przez istniejący adapter RobotControl."""
    operations = validate_ide_program(program, physical_approval)
    results = []

    try:
        for index, operation in enumerate(operations):
            kind = operation["type"]
            if kind == "wait":
                sleep(operation["seconds"])
                result = {"waited": operation["seconds"]}
            elif kind == "emotion":
                result = robot.emotion(operation["emotion"])
            elif kind == "gaze":
                result = robot.gaze(operation["offset"])
            elif kind == "motor_target":
                result = robot.motor_target(
                    operation["target"], operation["motor"], operation["angle"]
                )
            else:
                result = robot.stop()
            results.append({"step": index, "type": kind, "result": result})
    except Exception:
        try:
            robot.stop()
        except Exception:
            pass
        raise

    return {
        "executed": len(results),
        "simulation_only": False,
        "physical_approval_required": any(
            item["type"] == "motor_target" for item in operations
        ),
        "steps": results,
    }
