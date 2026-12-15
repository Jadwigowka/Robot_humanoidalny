"""Walidacja i geometria dla śledzenia ruchu robota."""

import math


ALLOWED_JOINTS = {
    3: {0, 3},  # prawe ramię: bark i łokieć
    4: {0, 3},  # lewe ramię: bark i łokieć
}
MAX_TARGET_ANGLE = 90


def calculate_joint_angle(point_a, point_b, point_c):
    """Zwraca kąt A-B-C w stopniach dla punktów 2D lub 3D."""
    if any(len(point) < 2 for point in (point_a, point_b, point_c)):
        raise ValueError("Punkty muszą zawierać co najmniej współrzędne x i y.")
    vector_a = [float(point_a[i]) - float(point_b[i]) for i in range(2)]
    vector_c = [float(point_c[i]) - float(point_b[i]) for i in range(2)]
    length_a = math.hypot(*vector_a)
    length_c = math.hypot(*vector_c)
    if length_a == 0 or length_c == 0:
        raise ValueError("Nie można obliczyć kąta dla pokrywających się punktów.")
    dot = vector_a[0] * vector_c[0] + vector_a[1] * vector_c[1]
    cosine = max(-1.0, min(1.0, dot / (length_a * length_c)))
    return math.degrees(math.acos(cosine))


def map_angle(value, source_min, source_max, target_min, target_max):
    """Liniowo mapuje kąt wejściowy na bezpieczny zakres silnika."""
    if source_max <= source_min:
        raise ValueError("Zakres źródłowy musi być rosnący.")
    if not -MAX_TARGET_ANGLE <= target_min < target_max <= MAX_TARGET_ANGLE:
        raise ValueError("Zakres silnika musi mieścić się w przedziale -90..90.")
    ratio = (float(value) - source_min) / (source_max - source_min)
    ratio = max(0.0, min(1.0, ratio))
    return round(target_min + ratio * (target_max - target_min))


def validate_joint_target(target, motor, angle):
    """Dopuszcza wyłącznie bark/łokieć ramion i ograniczony kąt docelowy."""
    try:
        if any(isinstance(value, bool) for value in (target, motor, angle)):
            raise ValueError
        target = int(target)
        motor = int(motor)
        angle = int(angle)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError("Kanał, silnik i kąt muszą być liczbami całkowitymi.") from error
    if motor not in ALLOWED_JOINTS.get(target, set()):
        raise ValueError("Śledzenie może sterować wyłącznie barkiem i łokciem ramion.")
    if not -MAX_TARGET_ANGLE <= angle <= MAX_TARGET_ANGLE:
        raise ValueError("Kąt docelowy musi mieścić się w zakresie -90..90.")
    return {"target": target, "motor": motor, "angle": angle}
