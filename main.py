import os, sys
os.environ.setdefault("KIVY_NO_ARGS", "1")
from kivy.config import Config
Config.set("graphics", "width", "800")
Config.set("graphics", "height", "480")
Config.set("graphics", "multisamples", "4")
Config.set("input", "mouse", "mouse,multitouch_on_demand")
if "--fullscreen" in sys.argv:          # use on the Raspberry Pi
    Config.set("graphics", "fullscreen", "auto")
    Config.set("graphics", "show_cursor", "0")

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
import config as C
from dashboard import Dashboard
from hardware import MockController

class CarACSimulatorApp(App):
    title = "Rear Seat AC Control Simulator"

    def build(self):
        return Dashboard(MockController(C.PM25_DEMO))

    def on_start(self):
        if "--shot" in sys.argv:
            Clock.schedule_once(lambda dt: (Window.screenshot(name="shot.png"), self.stop()), 2)

if __name__ == "__main__":
    CarACSimulatorApp().run()
