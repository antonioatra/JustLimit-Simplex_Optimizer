def round_money(value: float) -> float:
    return round(float(value or 0.0), 2)


def percent_variation(current_value: float, new_value: float) -> float:
    current = float(current_value or 0.0)
    new = float(new_value or 0.0)
    if current == 0:
        return 0.0 if new == 0 else 1.0
    return (new - current) / current
