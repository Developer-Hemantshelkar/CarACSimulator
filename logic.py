"""Pure calculation helpers for slider mapping, temperature formatting, and PM2.5 colours."""


def clamp(v, lo, hi):
    """Clamp v to the inclusive range [lo, hi]."""
    return max(lo, min(hi, v))


def value_from_y(y, top_y, bottom_y, lo, hi, step=1):
    """Map top-origin y coordinate to a stepped value; top_y maps to hi, bottom_y maps to lo."""
    if bottom_y == top_y:
        return lo
    ratio = clamp((bottom_y - y) / (bottom_y - top_y), 0.0, 1.0)
    raw = lo + ratio * (hi - lo)
    if step >= 1 and isinstance(lo, int) and isinstance(hi, int):
        return int(round(raw / step) * step)
    snapped = round(raw / step) * step
    return round(clamp(snapped, lo, hi), 2)


def y_from_value(v, top_y, bottom_y, lo, hi):
    """Map a value in [lo, hi] to its top-origin y coordinate."""
    if hi == lo:
        return bottom_y
    return bottom_y - (clamp(v, lo, hi) - lo) / (hi - lo) * (bottom_y - top_y)


def float_from_y(y, top_y, bottom_y, lo, hi):
    """Map top-origin y coordinate to a continuous float in [lo, hi] for silky sliding."""
    if bottom_y == top_y:
        return float(lo)
    ratio = clamp((bottom_y - y) / (bottom_y - top_y), 0.0, 1.0)
    return float(lo) + ratio * (float(hi) - float(lo))


def pm25_from_fan(fan_pos, fan_min=0, fan_max=7, pm_min=20, pm_max=100):
    """Map continuous fan position [fan_min..fan_max] smoothly to PM2.5 [20..100]."""
    if fan_max == fan_min:
        return float(pm_min)
    ratio = clamp((float(fan_pos) - float(fan_min)) / (float(fan_max) - float(fan_min)), 0.0, 1.0)
    return clamp(float(pm_min) + ratio * (float(pm_max) - float(pm_min)), float(pm_min), float(pm_max))


def _smoothstep(edge0, edge1, x):
    t = clamp((x - edge0) / max(edge1 - edge0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def boot_layer_alphas(progress):
    """Return staggered layer opacities (frame, controls, labels) matching the ref video startup.

    progress: 0.0 = pure black, 1.0 = fully illuminated dashboard.
    """
    p = clamp(progress, 0.0, 1.0)
    return (
        _smoothstep(0.00, 0.55, p),   # Stage 1: glass frame arches, gradient bars, seat outlines
        _smoothstep(0.28, 0.78, p),   # Stage 2: fan icons, chevrons, handles, seat cubes
        _smoothstep(0.52, 1.00, p),   # Stage 3: PM 2.5, white seat profiles, bottom bar & LEDs
    )


def format_temp(value):
    """Format temperature with one decimal place and degree Celsius symbol."""
    return f"{float(value):.1f}°C"


def pm25_color_hex(pm25, power=True, good_max=99):
    """Return hex color string for the PM2.5 readout matching the reference UI."""
    if not power:
        return "666666"
    return "15FF1E" if pm25 <= good_max else "D0121B"


def auto_clean_target_fan(pm25, current_fan, max_fan=7):
    """Return a recommended fan speed when AUTO CLEAN is enabled based on cabin PM2.5."""
    if pm25 >= 100:
        return max_fan
    if pm25 >= 85:
        return max(current_fan, 6)
    if pm25 >= 65:
        return max(current_fan, 5)
    if pm25 >= 40:
        return max(current_fan, 3)
    if pm25 >= 25:
        return max(current_fan, 2)
    return current_fan
