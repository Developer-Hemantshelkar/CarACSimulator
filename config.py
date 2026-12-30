"""Configuration and reference measurements for the Rear Seat AC Control Simulator.

Supports both 5-inch Raspberry Pi DSI TFT orientations seamlessly:
- Portrait:  480x800 (rotated DSI panel / matches reference video pixel-for-pixel)
- Landscape: 800x480 (native 5-inch Raspberry Pi DSI TFT panel, full-bleed layout)
"""

# Portrait reference canvas (480x800, top-left origin)
REF_W, REF_H = 480, 800
OX, OY = 0, 0

# Landscape 5-inch DSI TFT reference canvas (800x480, top-left origin)
LAND_W, LAND_H = 800, 480

# Default desktop preview window size (overridden automatically by --landscape or --rpi)
WIN_W, WIN_H = 480, 800

# Portrait slider coordinates
FAN_MIN, FAN_MAX = 0, 7
FAN_TOP, FAN_BOTTOM = 276.0, 571.0
FAN_CX = 157.0

TEMP_MIN, TEMP_MAX = 19.0, 28.0
TEMP_STEP = 0.1
TEMP_BUTTON_STEP = 0.5
TEMP_TOP, TEMP_BOTTOM = 263.0, 520.0
TEMP_CX = 326.0

# Landscape 800x480 slider coordinates (generous touch spacing for 5-inch fingers)
LAND_FAN_TOP, LAND_FAN_BOTTOM = 166.0, 344.0
LAND_FAN_CX = 285.0
LAND_TEMP_TOP, LAND_TEMP_BOTTOM = 166.0, 344.0
LAND_TEMP_CX = 515.0

# Initial states (matching the reference video right after boot fade-in)
INIT_FAN = 0
FAN_DEFAULT = 0          # lower fan icon smoothly returns to this default point
INIT_TEMP = 22.5
INIT_POWER = True
INIT_AUTO_CLEAN = True
INIT_AUTO_AC = True
INIT_SEATS = [0, 2]      # [left_level, right_level], each 0..3

# PM 2.5 simulation / display settings (0..100: 0, 1*14..6*14, 7->100)
PM25_MIN = 0
PM25_MAX = 100
PM25_STEP_PER_FAN = 14
PM25_DEMO = 0            # starting cabin reading at fan 0
PM25_GOOD_MAX = 99       # green when 0..99, red when 100

# Staged automotive startup / power fade & smooth slider animation durations (seconds)
BOOT_FADE_DURATION = 2.6
POWER_FADE_DURATION = 0.85
FAN_SWEEP_DURATION = 0.90
TEMP_SWEEP_DURATION = 0.85

# Inertial / momentum slider physics (balanced friction/damping + smooth ease-out)
SLIDER_FRICTION = 5.4            # slightly firmer damping for smooth, controlled coasting
SLIDER_VEL_MIN = 0.06            # whisper-soft stop threshold without lingering creep
SLIDER_TAP_MIN_DUR = 0.26        # smooth ease-out deceleration on short taps
SLIDER_TAP_MAX_DUR = 0.56        # silky ease-out glide duration across full bar

# Raspberry Pi 5-inch DSI target frame rate & capacitive touch padding
TARGET_FPS = 60
TOUCH_PAD = 18.0         # extra hit-box margin (reference px) for effortless fingertip control

# Optional custom font path; Kivy's built-in Roboto is used if absent
FONT = "assets/fonts/ui.ttf"
