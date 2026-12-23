# Rear Seat AC Control Simulator (UI only, no vehicle hardware)

## Windows (VS Code terminal, in this folder)
    py -3.12 -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    python main.py
    python -m pytest
Compare with your design:
    python main.py --shot
    python compare.py reference.jpeg      (your original two-design image)

## Raspberry Pi OS (not yet tested on a Pi)
    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    python main.py --fullscreen
Verify the display revision against your Pi model first. If touch registers twice or is offset,
check the [input] section of ~/.kivy/config.ini.

## Files
- main.py: window setup and start-up (replaces your old main.py)
- dashboard.py: drawing and touch handling
- config.py: slider travel, PM2.5 demo value, font path
- logic.py: slider value calculations
- hardware.py: mock controller
- compare.py: overlay, difference and side-by-side images
- tests/test_logic.py: unit tests
