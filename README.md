# Rear Seat AC Control Simulator (Kivy / Python)

Customized for a **5-inch Raspberry Pi DSI TFT** capacitive touch display. The UI automatically adapts full-bleed on startup to either:
- **Landscape `800×480`** (native 5-inch Raspberry Pi DSI TFT panel)
- **Portrait `480×800`** (rotated DSI panel matching the reference video pixel-for-pixel)

## Desktop Setup & Run
```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py                   # Fullscreen (auto portrait or landscape)
python main.py --windowed        # 480x800 portrait desktop window
python main.py --windowed --landscape  # 800x480 landscape desktop window
```

## Raspberry Pi 5-inch DSI TFT Setup
```bash
sudo apt update
sudo apt install -y python3-venv python3-pip libsdl2-dev libsdl2-image-dev libsdl2-mixer-dev libsdl2-ttf-dev
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 main.py                  # Opens fullscreen automatically with DSI single-touch fix
```

### Auto-Launch on Boot (systemd)
```bash
chmod +x scripts/run_rpi.sh
sudo cp scripts/car-ac-simulator.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now car-ac-simulator.service
```
*(Edit `User=` and `WorkingDirectory=` inside the service file if your username or folder path differs from `/home/pi/CarACSimulator`.)*

### CLI Flags
- *(default)* — fullscreen borderless, hidden cursor, duplicate touch providers stripped (`mtdev`/`hidinput` disabled so taps never double-fire), 60 FPS cap (`ESC` exits cleanly).
- `--windowed` — open in a normal window instead of fullscreen.
- `--landscape` / `--portrait` — pick initial desktop window orientation.
- `--show-cursor` — keep mouse cursor visible in fullscreen.
- `--keep-input` — keep existing Kivy `[input]` providers untouched if desired.
- `--demo` — replay the scripted reference walkthrough after startup.
- `--no-boot-anim` — skip the staggered startup fade-in for instant-on.
- `--shot` — save `shot.png` right after startup and exit.

### Run Tests
```bash
python -m pytest
```

## Controls
- **Fan Slider (left)**: smooth drag with balanced friction, ease-out deceleration, and inertial momentum gliding between `0` and `7` (settles gently onto the nearest notch). Sliding smoothly increments/decrements `PM 2.5` within **0–100** (`0 → 0`, `1 → 14`, `2 → 28`, `3 → 42`, `4 → 56`, `5 → 70`, `6 → 84`, `7 → 100`; emerald green `0–99`, ruby red `100`).
- **Upper / Lower Fan Icons**: tap the upper or lower fan icon to smoothly step fan speed up or down by **1 level** (`0–7`, with `PM 2.5` updating along with it).
- **Temperature Slider (right)**: smooth drag with balanced friction, ease-out deceleration, and inertial momentum gliding between `19.0°C` and `28.0°C` (`0.1°C` precision). Tapping the red `^` or blue `v` arrow smoothly steps temperature up or down by **`0.5°C`**.
- **PM 2.5 (top center)**: strictly **0–100**; tap directly on the readout to smoothly sweep between `0` and `100`.
- **Seat Ventilation Panels (left & right)**: tap strictly inside either sloped panel to cycle cooling level (`0 → 1 → 2 → 3 → 0`).
- **Startup Animation**: staggered OLED ignition fade-in with both slider bars growing smoothly from short to full length.
- **Bottom Bar**: `AUTO CLEAN` (toggles indicator only), center power button (**shows `OFF` when screen is on, `ON` when screen is off**), `AUTO AC` (toggles indicator only). Each control only responds directly on its visible button area—empty surrounding space is ignored.
