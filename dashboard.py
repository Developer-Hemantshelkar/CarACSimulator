import os
from kivy.animation import Animation
from kivy.properties import NumericProperty
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Line, Mesh, Rectangle, RoundedRectangle, Ellipse, PushMatrix, PopMatrix, Translate, Scale, Rotate
from kivy.graphics.texture import Texture
from kivy.uix.widget import Widget
import config as C
from logic import value_from_y, y_from_value

def rgb(h, a=1):
    return tuple(int(h[i:i+2], 16)/255 for i in (0, 2, 4)) + (a,)

def gradient(stops):
    """Vertical texture from [(position 0=top..1=bottom, hex)]."""
    buf = bytearray()
    for i in range(255, -1, -1):
        t = i/255
        for (p, a), (q, b) in zip(stops, stops[1:]):
            if p <= t <= q:
                f = (t-p)/(q-p)
                buf += bytes(int((x+(y-x)*f)*255+.5) for x, y in zip(rgb(a)[:3], rgb(b)[:3]))
                break
    tex = Texture.create(size=(1, 256), colorfmt="rgb")
    tex.blit_buffer(bytes(buf), colorfmt="rgb", bufferfmt="ubyte")
    return tex

def Y(y):
    return C.REF_H - (y - C.OY)

def X(x):
    return x - C.OX

def pts(*p):
    out = []
    for x, y in p:
        out += [X(x), Y(y)]
    return out

def curve(a, c, b, n=12):
    return [tuple((1-t)**2*a[k] + 2*(1-t)*t*c[k] + t*t*b[k] for k in (0, 1))
            for t in (i/n for i in range(n+1))]

class Dashboard(Widget):
    fade = NumericProperty(0)      # 0 = normal, 1 = black

    def __init__(self, controller, **kw):
        super().__init__(**kw)
        self.ctl = controller
        self.fan, self.temp = 7, 18
        self.power, self.clean, self.auto = True, False, True
        self.seats = [2, 3]
        self.fan_tex = gradient([(0, "D8DEFC"), (.3, "AEB4CC"), (1, "14151A")])
        self.temp_tex = gradient([(0, "B50005"), (.5, "56106A"), (1, "0018C0")])
        for name in ("fan", "temp", "clean", "auto", "power"):
            self._send(name)
        self.bind(pos=self.redraw, size=self.redraw, fade=self.redraw)

    def _send(self, name):
        method = {"fan": "set_fan_speed", "temp": "set_temperature", "clean": "set_auto_clean",
                  "auto": "set_auto_ac", "power": "set_power"}[name]
        getattr(self.ctl, method)(getattr(self, name))

    def _transform(self):
        s = min(self.width/C.REF_W, self.height/C.REF_H)
        return s, self.x+(self.width-C.REF_W*s)/2, self.y+(self.height-C.REF_H*s)/2

    def line(self, p, color="FFFFFF", a=1, w=1):
        Color(*rgb(color, a))
        Line(points=pts(*p), width=w)

    def box(self, x, y, w, h, color, r=0, a=1):
        Color(*rgb(color, a))
        RoundedRectangle(pos=(X(x), Y(y+h)), size=(w, h), radius=[r])

    def quad(self, p, tex):
        Color(1, 1, 1, 1)
        top, bot = p[0][1], p[2][1]
        v = []
        for x, y in p:
            v += [X(x), Y(y), .5, (bot-y)/(bot-top)]
        Mesh(vertices=v, indices=[0, 1, 2, 3], mode="triangle_fan", texture=tex)

    def text(self, s, cx, cy, size, color="FFFFFF"):
        kw = {"font_name": C.FONT} if os.path.exists(C.FONT) else {}
        lab = CoreLabel(text=s, font_size=size, **kw)
        lab.refresh()
        w, h = lab.texture.size
        Color(*rgb(color))
        Rectangle(texture=lab.texture, pos=(X(cx)-w/2, Y(cy)-h/2), size=(w, h))

    def fan_icon(self, cx, cy, r):
        PushMatrix()
        Translate(X(cx), Y(cy))
        for _ in range(4):
            Color(1, 1, 1, 1)
            Ellipse(pos=(-r*.12, r*.12), size=(r*.58, r*.88))
            Ellipse(pos=(-r*.45, r*.5), size=(r*.7, r*.5))
            Rotate(angle=90, axis=(0, 0, 1))
        Ellipse(pos=(-r*.34, -r*.34), size=(r*.68, r*.68))
        Color(0, 0, 0, 1)
        Ellipse(pos=(-r*.17, -r*.17), size=(r*.34, r*.34))
        PopMatrix()

    def redraw(self, *_):
        s, ox, oy = self._transform()
        self.canvas.clear()
        with self.canvas:
            Color(0, 0, 0, 1)
            Rectangle(pos=self.pos, size=self.size)
            PushMatrix()
            Translate(ox, oy, 0)
            Scale(s, s, 1)
            # glass panel: soft glows, then silver edges
            for i in range(14):
                self.box(215, 80+i, 680, 1, "FFFFFF", a=.09*(1-i/14))
                self.box(318, 512-i, 472, 1, "FFFFFF", a=.22*(1-i/14))
            self.line([(106,161),(155,98)], a=.3)
            self.line(curve((155,98),(172,79),(197,79)) + curve((915,79),(940,79),(955,98)), a=.75)
            self.line([(955,98),(1005,160)], a=.3)
            self.line([(228,431),(262,465)], a=.25)
            self.line([(884,428),(848,465)], a=.25)
            self.line([(262,465)] + curve((295,498),(310,514),(330,514))
                      + curve((778,514),(800,514),(815,498)) + [(848,465)], a=.7)
            # seat panels, drawn once and mirrored
            for m in (lambda x: x, lambda x: 1111-x):
                p = ([(92,238),(174,238)] + curve((174,238),(194,238),(197,254))
                     + [(226,383)] + curve((226,383),(228,391),(219,391)) + [(92,391)])
                self.line([(m(x), y) for x, y in p], a=.8)
                back = [(151,294),(155,290),(160,291),(165,314),(192,317),(196,322),(192,332),(157,332)]
                Color(1, 1, 1, 1)
                v = []
                for x, y in [(160,320)] + back + [back[0]]:
                    v += [X(m(x)), Y(y), 0, 0]
                Mesh(vertices=v, indices=list(range(len(v)//4)), mode="triangle_fan")
            for side, x in enumerate((115, 977)):
                for i, y in enumerate((340, 307, 273)):
                    self.box(x, y, 18, 18, "0866FF" if i < self.seats[side] else "333333", 2)
            # fan slider
            self.quad([(345,153),(392,153),(374,462),(361,462)], self.fan_tex)
            self.fan_icon(366, 124, 25)
            self.fan_icon(366, 481, 15)
            fy = y_from_value(self.fan, C.FAN_TOP, C.FAN_BOTTOM, 0, 7)
            self.handle(316, fy-28.5, 106, 57, "%d" % self.fan, 368, fy-3, 22)
            # temperature slider
            self.quad([(724,141),(773,141),(773,463),(724,463)], self.temp_tex)
            self.line([(724,123),(749,102),(774,123)], "D01818")
            self.line([(724,478),(749,498),(774,478)], "1830B0")
            ty = y_from_value(self.temp, C.TEMP_TOP, C.TEMP_BOTTOM, 16, 30)
            self.handle(695, ty-29, 108, 58, "%d° C" % self.temp, 749, ty-1, 20)
            # PM2.5
            pm = self.ctl.get_pm25()
            color = "777777" if not self.power else ("00E640" if pm <= C.PM25_GOOD_MAX else "D0121B")
            self.text("PM 2.5", 555, 290, 31)
            self.text(str(pm), 557, 335, 31, color)
            # bottom panel
            self.line([(106,591),(183,535)], a=.4)
            self.line(curve((183,535),(188,531),(196,531)) + curve((916,531),(924,531),(929,535)), a=.8)
            self.line([(929,535),(1005,591)], a=.4)
            for x in (433, 666):
                self.line([(x,544),(x,589)], a=.8)
            self.box(277, 548, 54, 7, "15F028" if self.clean else "444444", 2)
            self.box(787, 548, 54, 7, "15F028" if self.auto else "444444", 2)
            self.text("AUTO CLEAN", 303, 569, 16)
            self.text("ON" if self.power else "OFF", 552, 567, 16)
            self.text("AUTO AC", 813, 569, 16)
            if self.fade > 0:
                self.box(C.OX, C.OY, C.REF_W, C.REF_H, "000000", a=self.fade)
            if not self.power:
                self.text("ON", 552, 567, 16)
            PopMatrix()

    def press_button(self, name):
        if name == "power":
            self.power = not self.power
            self._send("power")
            Animation.cancel_all(self, "fade")
            Animation(fade=0 if self.power else 1, duration=1.0).start(self)
        else:
            on = not getattr(self, name)
            setattr(self, name, on)
            self._send(name)
            if name == "clean":
                self.fan = 4 if on else 0
                self._send("fan")
            else:
                self.temp = 22 if on else 16
                self._send("temp")
        self.redraw()

    def handle(self, x, y, w, h, label, tx, ty, size):
        self.box(x, y, w, h, "34353C", 9, .72)
        Color(1, 1, 1, 1)
        Line(rounded_rectangle=(X(x), Y(y+h), w, h, 9), width=1.2)
        self.text(label, tx, ty, size)

    def _ref(self, touch):
        s, ox, oy = self._transform()
        return (touch.x-ox)/s + C.OX, C.REF_H - (touch.y-oy)/s + C.OY

    def _slide(self, name, y):
        args = (C.FAN_TOP, C.FAN_BOTTOM, 0, 7) if name == "fan" else (C.TEMP_TOP, C.TEMP_BOTTOM, 16, 30)
        if not self.power:
            return
        v = value_from_y(y, *args)
        if v != getattr(self, name):
            setattr(self, name, v)
            self._send(name)
            self.redraw()

    def on_touch_down(self, touch):
        x, y = self._ref(touch)
        if not self.power and not (y >= 531 and 433 <= x < 666):
            return True              # standby: only the ON button responds
        if 140 <= y <= 470 and (300 <= x <= 440 or 685 <= x <= 815):
            name = "fan" if x < 500 else "temp"
            touch.grab(self)
            touch.ud["slider"] = name
            self._slide(name, y)
            return True
        if y >= 531 and 183 <= x <= 929:
            name = "clean" if x < 433 else "power" if x < 666 else "auto"
            self.press_button(name)
            return True
        elif 238 <= y <= 391 and (x <= 226 or x >= 884):
            side = 0 if x < 500 else 1
            self.seats[side] = (self.seats[side]+1) % 4
        else:
            return False
        self.redraw()
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return False
        self._slide(touch.ud["slider"], self._ref(touch)[1])
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return False
        touch.ungrab(self)
        return True
