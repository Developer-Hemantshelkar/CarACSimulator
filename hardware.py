class MockController:
    """Stores state only. Never drives vehicle hardware."""
    def __init__(self, pm25=100):
        self.state, self._pm25 = {}, pm25
    def set_fan_speed(self, v): self.state["fan"] = v
    def set_temperature(self, v): self.state["temperature"] = v
    def set_auto_clean(self, on): self.state["auto_clean"] = on
    def set_auto_ac(self, on): self.state["auto_ac"] = on
    def set_power(self, on): self.state["power"] = on
    def get_pm25(self): return self._pm25
