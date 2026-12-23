from logic import value_from_y, y_from_value

def test_fan_limits():
    assert value_from_y(-100, 195.5, 434, 0, 7) == 7
    assert value_from_y(900, 195.5, 434, 0, 7) == 0

def test_fan_round_trip():
    for v in range(8):
        assert value_from_y(y_from_value(v, 195.5, 434, 0, 7), 195.5, 434, 0, 7) == v

def test_temperature():
    for v in range(16, 31):
        assert value_from_y(y_from_value(v, 170, 416, 16, 30), 170, 416, 16, 30) == v
    assert abs(y_from_value(18, 170, 416, 16, 30) - 381) < 1
