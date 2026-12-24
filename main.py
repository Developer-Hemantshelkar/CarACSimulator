"""Entry point for the Rear Seat AC Control Simulator (Kivy).

Defaults to fullscreen mode with Raspberry Pi 5-inch DSI touch safeguards enabled
so running `python main.py` directly opens full-screen cleanly in either portrait
(480x800) or landscape (800x480) with reliable single-touch input.

Optional flags:
    --windowed        Open in a desktop window instead of fullscreen
    --landscape       With --windowed, open as 800x480 landscape
    --portrait        With --windowed, open as 480x800 portrait
    --show-cursor     Keep the mouse cursor visible in fullscreen
    --keep-input      Do not strip extra Kivy [input] providers (mtdev/hidinput)
    --demo            Play the scripted reference video walkthrough after startup
    --no-boot-anim    Skip the staggered startup fade-in (instant-on)
    --shot            Capture shot.png right after startup and exit
"""

import os
import sys

os.environ.setdefault("KIVY_NO_ARGS", "1")

import config as C
from kivy.config import Config

is_windowed = "--windowed" in sys.argv
is_landscape = "--landscape" in sys.argv

# Default window geometry (used when --windowed or before fullscreen handshake)
if is_landscape:
    Config.set("graphics", "width", str(C.LAND_W))
    Config.set("graphics", "height", str(C.LAND_H))
else:
    Config.set("graphics", "width", str(C.WIN_W))
    Config.set("graphics", "height", str(C.WIN_H))

Config.set("graphics", "resizable", "1")
Config.set("graphics", "maxfps", str(C.TARGET_FPS))
Config.set("graphics", "multisamples", "2")

# Prevent duplicate touch events on Raspberry Pi 5-inch DSI capacitive panels:
# On Pi OS X11/Wayland, mtdev/hidinput + SDL2 mouse both fire for the same tap,
# which makes ON/OFF and toggle buttons instantly flip back.
if "--keep-input" not in sys.argv and Config.has_section("input"):
    for opt in list(Config.options("input")):
        if opt != "mouse":
            Config.remove_option("input", opt)
Config.set("input", "mouse", "mouse,disable_multitouch")

# Open fullscreen by default (works automatically for both portrait & landscape screens)
if not is_windowed:
    Config.set("graphics", "fullscreen", "auto")
    Config.set("graphics", "borderless", "1")
    if "--show-cursor" not in sys.argv:
        Config.set("graphics", "show_cursor", "0")

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window

from dashboard import Dashboard
from hardware import MockController


class CarACSimulatorApp(App):
    title = "Rear Seat AC Control Simulator"

    def build(self):
        Window.clearcolor = (0, 0, 0, 1)
        Window.bind(on_keyboard=self._on_keyboard)
        skip_boot = "--no-boot-anim" in sys.argv
        dash = Dashboard(MockController(C.PM25_DEMO), skip_boot_anim=skip_boot)
        # Re-sync layout right after SDL2 finishes entering fullscreen
        Clock.schedule_once(lambda dt: dash.redraw(), 0.05)
        Clock.schedule_once(lambda dt: dash.redraw(), 0.25)
        if "--demo" in sys.argv:
            delay = 0.4 if skip_boot else C.BOOT_FADE_DURATION + 0.4
            Clock.schedule_once(lambda dt: dash.start_demo_sequence(), delay)
        return dash

    def _on_keyboard(self, window, key, scancode, codepoint, modifier):
        # Press Escape to exit cleanly when running fullscreen
        if key == 27:
            self.stop()
            return True
        return False

    def on_start(self):
        if "--shot" in sys.argv:
            delay = 0.5 if "--no-boot-anim" in sys.argv else C.BOOT_FADE_DURATION + 0.5
            Clock.schedule_once(
                lambda dt: (Window.screenshot(name="shot.png"), self.stop()),
                delay,
            )


if __name__ == "__main__":
    CarACSimulatorApp().run()
