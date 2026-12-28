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
        _smoothstep(0.00, 0.52, p),   # Stage 1: glass frame arches, growing gradient bars, seat outlines
        _smoothstep(0.32, 0.80, p),   # Stage 2: fan icons, chevrons, handles, seat cubes
        _smoothstep(0.56, 1.00, p),   # Stage 3: PM 2.5, white seat profiles, bottom bar & glowing LEDs
    )


def bar_growth_factor(progress):
    """Return vertical expansion factor [0.0..1.0] so slider bars grow smoothly short -> long on startup."""
    p = clamp(progress, 0.0, 1.0)
    t = clamp((p - 0.04) / 0.62, 0.0, 1.0)
    # Ease-out cubic deceleration as bars reach full height
    return 1.0 - (1.0 - t) ** 3


def temp_glow_hex(temp, t_min=19.0, t_max=28.0):
    """Return RGB hex glow color matching temperature: sapphire blue -> royal violet -> ruby red."""
    ratio = clamp((float(temp) - float(t_min)) / max(float(t_max) - float(t_min), 1e-6), 0.0, 1.0)
    stops = [
        (0.00, (0x0A, 0x63, 0xFF)),  # electric sapphire
        (0.50, (0x8A, 0x24, 0xD8)),  # royal violet-magenta
        (1.00, (0xFF, 0x1E, 0x38)),  # luminous ruby crimson
    ]
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        if p0 <= ratio <= p1:
            f = (ratio - p0) / max(p1 - p0, 1e-6)
            r = int(round(c0[0] + (c1[0] - c0[0]) * f))
            g = int(round(c0[1] + (c1[1] - c0[1]) * f))
            b = int(round(c0[2] + (c1[2] - c0[2]) * f))
            return f"{r:02X}{g:02X}{b:02X}"
    return "FF1E38"


def format_temp(value):
    """Format temperature with one decimal place and degree Celsius symbol."""
    return f"{float(value):.1f}°C"


def pm25_color_hex(pm25, power=True, good_max=99):
    """Return vivid OLED hex color string for the PM2.5 readout."""
    if not power:
        return "666B7A"
    return "20FF6B" if pm25 <= good_max else "FF2438"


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


def seat_level_from_slider(value, lo, hi):
    """Map slider value in [lo..hi] to seat blue indicator level (0..3):
    - at lo (0 or 19.0°C): 0 buttons on
    - above lo up to midpoint: 1st button on
    - from midpoint up to below hi: 2nd button on
    - at hi (7 or 28.0°C): 3rd button on
    """
    ratio = clamp((float(value) - float(lo)) / max(float(hi) - float(lo), 1e-6), 0.0, 1.0)
    if ratio <= 0.01:
        return 0
    if ratio < 0.50:
        return 1
    if ratio < 0.99:
        return 2
    return 3


def slider_value_for_seat_level(level, lo, hi, step=None):
    """Inverse of seat_level_from_slider: return canonical slider target for seat level 0..3."""
    lvl = int(clamp(level, 0, 3))
    lo_f, hi_f = float(lo), float(hi)
    span = hi_f - lo_f
    targets = {
        0: lo_f,
        1: lo_f + span * 0.28,
        2: lo_f + span * 0.60,
        3: hi_f,
    }
    val = targets[lvl]
    if step == 1:
        return int(round(val))
    if step is not None and step > 0:
        return round(round(val / step) * step, 2)
    return val
