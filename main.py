"""Entry point for the Rear Seat AC Control Simulator (Kivy).

Flags:
    --rpi             5-inch Raspberry Pi DSI fullscreen mode (hides cursor, single-touch safe, 60 FPS)
    --fullscreen      Fullscreen mode without modifying touch config
    --landscape       Start desktop preview in 800x480 landscape (native 5-inch DSI panel)
    --portrait        Start desktop preview in 480x800 portrait (rotated DSI panel / ref video)
    --demo            Play the scripted reference video walkthrough after startup
    --no-boot-anim    Skip the staggered startup fade-in (instant-on)
    --shot            Capture shot.png right after startup and exit
"""

import os
import sys

os.environ.setdefault("KIVY_NO_ARGS", "1")

import config as C
from kivy.config import Config

is_rpi = "--rpi" in sys.argv
is_fullscreen = is_rpi or ("--fullscreen" in sys.argv)
is_landscape = "--landscape" in sys.argv

if is_landscape:
    Config.set("graphics", "width", str(C.LAND_W))
    Config.set("graphics", "height", str(C.LAND_H))
else:
    Config.set("graphics", "width", str(C.WIN_W))
    Config.set("graphics", "height", str(C.WIN_H))

Config.set("graphics", "resizable", "1")
Config.set("graphics", "maxfps", str(C.TARGET_FPS))
Config.set("graphics", "multisamples", "2" if is_rpi else "4")

if is_rpi:
    # Disable multi-touch emulation dots and double-tap conflicts on 5-inch DSI capacitive panels
    Config.set("input", "mouse", "mouse,disable_multitouch")
    Config.set("graphics", "show_cursor", "0")
else:
    Config.set("input", "mouse", "mouse,multitouch_on_demand")

if is_fullscreen:
    Config.set("graphics", "fullscreen", "auto")
    Config.set("graphics", "borderless", "1")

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
        if "--demo" in sys.argv:
            delay = 0.4 if skip_boot else C.BOOT_FADE_DURATION + 0.4
            Clock.schedule_once(lambda dt: dash.start_demo_sequence(), delay)
        return dash

    def _on_keyboard(self, window, key, scancode, codepoint, modifier):
        # Press Escape to exit cleanly when running fullscreen on Raspberry Pi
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
