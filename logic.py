def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def value_from_y(y, top_y, bottom_y, lo, hi):
    """Top-origin y to an integer value; top_y gives hi."""
    ratio = clamp((bottom_y - y) / (bottom_y - top_y), 0, 1)
    return int(lo + ratio * (hi - lo) + 0.5)

def y_from_value(v, top_y, bottom_y, lo, hi):
    return bottom_y - (clamp(v, lo, hi) - lo) / (hi - lo) * (bottom_y - top_y)
