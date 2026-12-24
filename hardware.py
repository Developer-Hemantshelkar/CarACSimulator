"""Mock cabin climate controller with optional PM2.5 simulation (no vehicle hardware)."""


class MockController:
    """Stores AC control state and simulates realistic PM2.5 air-quality readings."""

    def __init__(self, pm25=20):
        self.state = {
            "fan": 0,
            "temperature": 22.5,
            "auto_clean": True,
            "auto_ac": True,
            "power": True,
            "seat_left": 0,
            "seat_right": 2,
        }
        self._pm25 = float(pm25)

    def set_fan_speed(self, v):
        self.state["fan"] = int(v)

    def set_temperature(self, v):
        self.state["temperature"] = round(float(v), 1)

    def set_auto_clean(self, on):
        self.state["auto_clean"] = bool(on)

    def set_auto_ac(self, on):
        self.state["auto_ac"] = bool(on)

    def set_power(self, on):
        self.state["power"] = bool(on)

    def set_seat_level(self, side, level):
        key = "seat_left" if side == 0 else "seat_right"
        self.state[key] = int(level)

    def set_pm25(self, value):
        self._pm25 = max(20.0, min(100.0, float(value)))

    def get_pm25(self):
        return int(round(max(20.0, min(100.0, self._pm25))))

    def step_simulation(self, dt):
        """Optional gentle drift keeping cabin PM2.5 strictly within 20..100."""
        self._pm25 = max(20.0, min(100.0, self._pm25))
        return self.get_pm25()
