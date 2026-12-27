"""Main Kivy dashboard widget adapted for both 480x800 portrait and 800x480 landscape
5-inch Raspberry Pi DSI TFT capacitive touch displays.
"""

import os
import time
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.text import Label as CoreLabel
from kivy.graphics import (
    Color,
    Ellipse,
    Line,
    Mesh,
    PopMatrix,
    PushMatrix,
    Rectangle,
    Rotate,
    RoundedRectangle,
    Scale,
    Translate,
)
from kivy.graphics.texture import Texture
from kivy.properties import NumericProperty
from kivy.uix.widget import Widget

import config as C
from logic import (
    boot_layer_alphas,
    clamp,
    float_from_y,
    format_temp,
    pm25_color_hex,
    pm25_from_fan,
    y_from_value,
)


def rgb(hex_code, a=1.0):
    return tuple(int(hex_code[i : i + 2], 16) / 255.0 for i in (0, 2, 4)) + (a,)


def vertical_gradient(stops):
    """Create a 1x256 vertical RGB Texture from [(pos 0=top..1=bottom, 'RRGGBB')]."""
    buf = bytearray()
    for i in range(255, -1, -1):
        t = i / 255.0
        for (p, col_a), (q, col_b) in zip(stops, stops[1:]):
            if p <= t <= q:
                span = max(q - p, 1e-6)
                f = (t - p) / span
                ca, cb = rgb(col_a)[:3], rgb(col_b)[:3]
                buf += bytes(int((ca[k] + (cb[k] - ca[k]) * f) * 255 + 0.5) for k in range(3))
                break
    tex = Texture.create(size=(1, 256), colorfmt="rgb")
    tex.blit_buffer(bytes(buf), colorfmt="rgb", bufferfmt="ubyte")
    tex.wrap = "clamp_to_edge"
    return tex


def curve(a, ctrl, b, n=14):
    """Quadratic Bezier polyline from a to b with control point ctrl."""
    return [
        tuple((1 - t) ** 2 * a[k] + 2 * (1 - t) * t * ctrl[k] + t * t * b[k] for k in (0, 1))
        for t in (i / n for i in range(n + 1))
    ]


class Dashboard(Widget):
    """Responsive portrait/landscape Rear Seat AC Control UI for 5-inch Raspberry Pi DSI displays."""

    boot = NumericProperty(0.0)         # 0.0 = pure black, 1.0 = full OLED brightness (staged ignition)
    fan_pos = NumericProperty(0.0)      # continuous fan position [0.0 .. 7.0] for silky sliding
    temp_pos = NumericProperty(22.5)    # continuous temp position [19.0 .. 28.0]
    pm25_pos = NumericProperty(20.0)    # continuous PM2.5 reading strictly in [20.0 .. 100.0]

    def __init__(self, controller, skip_boot_anim=False, **kw):
        super().__init__(**kw)
        self.ctl = controller

        self.power = C.INIT_POWER
        self.clean = C.INIT_AUTO_CLEAN
        self.auto = C.INIT_AUTO_AC
        self.seats = list(C.INIT_SEATS)

        self.fan_pos = float(C.INIT_FAN)
        self.temp_pos = float(C.INIT_TEMP)
        self.pm25_pos = float(clamp(C.PM25_DEMO, C.PM25_MIN, C.PM25_MAX))

        self._label_cache = {}
        self._demo_event = None
        self._demo_elapsed = 0.0
        self._cur_ref_w = C.REF_W
        self._cur_ref_h = C.REF_H

        # Touch safety state for 5-inch Raspberry Pi DSI capacitive screens
        self._active_touch_uid = None
        self._active_slider = None
        self._last_tap_ts = {}
        self._tap_cooldown = 0.32       # prevents accidental double-fire / bounce
        self._power_cooldown = 0.45     # extra guard on ON/OFF toggle

        # Precomputed gradient textures (zero per-frame allocation on Raspberry Pi GPU)
        self.fan_tex = vertical_gradient([
            (0.00, "D7DAFE"),
            (0.32, "AEB0CB"),
            (0.66, "5C5E6B"),
            (1.00, "14151A"),
        ])
        self.temp_tex = vertical_gradient([
            (0.00, "9A000D"),
            (0.24, "8C001D"),
            (0.48, "5A0052"),
            (0.76, "230F93"),
            (1.00, "0417B7"),
        ])

        self._sync_controller()
        self.bind(
            pos=self.redraw,
            size=self.redraw,
            boot=self.redraw,
            fan_pos=self._on_fan_pos,
            temp_pos=self._on_temp_pos,
            pm25_pos=self._on_pm25_pos,
        )

        if skip_boot_anim:
            self.boot = 1.0
        else:
            # Staged automotive ignition fade-in matching reference video (00:00 -> 00:04)
            self.replay_startup()

    def _is_landscape(self):
        return self.width > self.height

    def _layout(self):
        """Return active orientation geometry dictionary."""
        if self._is_landscape():
            return {
                "landscape": True,
                "w": C.LAND_W,
                "h": C.LAND_H,
                "pm_cx": 400.0,
                "pm_y": 62.0,
                "pm_val_y": 95.0,
                "pm_size": 24,
                "fan_cx": C.LAND_FAN_CX,
                "fan_bar_top": 146.0,
                "fan_bar_bot": 362.0,
                "fan_bar_tw": 34.0,
                "fan_bar_bw": 14.0,
                "fan_top": C.LAND_FAN_TOP,
                "fan_bot": C.LAND_FAN_BOTTOM,
                "fan_hi_icon": (C.LAND_FAN_CX, 118.0, 17.5),
                "fan_lo_icon": (C.LAND_FAN_CX, 386.0, 11.0),
                "fan_handle": (82.0, 42.0, 20),
                "temp_cx": C.LAND_TEMP_CX,
                "temp_bar_top": 146.0,
                "temp_bar_bot": 362.0,
                "temp_bar_w": 38.0,
                "temp_top": C.LAND_TEMP_TOP,
                "temp_bot": C.LAND_TEMP_BOTTOM,
                "temp_hi_y": 118.0,
                "temp_lo_y": 386.0,
                "temp_handle": (88.0, 42.0, 19),
                "bar_y": 416.0,
                "btn_div1": 266.0,
                "btn_div2": 534.0,
                "btn_led_y": 436.0,
                "btn_txt_y": 456.0,
                "btn_centers": (133.0, 400.0, 667.0),
                "seat_y_top": 176.0,
                "seat_y_bot": 334.0,
                "seat_box_h_min": 166.0,
                "seat_box_h_max": 344.0,
                "seat_w": 132.0,
            }
        return {
            "landscape": False,
            "w": C.REF_W,
            "h": C.REF_H,
            "pm_cx": 240.0,
            "pm_y": 86.0,
            "pm_val_y": 118.0,
            "pm_size": 26,
            "fan_cx": C.FAN_CX,
            "fan_bar_top": 238.0,
            "fan_bar_bot": 595.0,
            "fan_bar_tw": 38.0,
            "fan_bar_bw": 14.0,
            "fan_top": C.FAN_TOP,
            "fan_bot": C.FAN_BOTTOM,
            "fan_hi_icon": (C.FAN_CX, 200.0, 19.0),
            "fan_lo_icon": (C.FAN_CX, 620.0, 11.5),
            "fan_handle": (82.0, 44.0, 21),
            "temp_cx": C.TEMP_CX,
            "temp_bar_top": 240.0,
            "temp_bar_bot": 597.0,
            "temp_bar_w": 41.0,
            "temp_top": C.TEMP_TOP,
            "temp_bot": C.TEMP_BOTTOM,
            "temp_hi_y": 206.0,
            "temp_lo_y": 626.0,
            "temp_handle": (84.0, 44.0, 19),
            "bar_y": 732.0,
            "btn_div1": 160.0,
            "btn_div2": 320.0,
            "btn_led_y": 753.0,
            "btn_txt_y": 771.0,
            "btn_centers": (80.0, 240.0, 400.0),
            "seat_y_top": 338.0,
            "seat_y_bot": 464.0,
            "seat_box_h_min": 330.0,
            "seat_box_h_max": 474.0,
            "seat_w": 108.0,
        }

    def _to_y(self, y, h):
        return h - y

    def _horizontal_alpha_line(self, x0, x1, y, h, max_alpha=0.85, thickness=1.2, steps=28):
        step_w = (x1 - x0) / steps
        th = max(thickness, 1.0)
        ry = self._to_y(y, h) - th * 0.5
        for i in range(steps):
            mid = (i + 0.5) / steps
            edge = min(mid / 0.18, (1.0 - mid) / 0.18, 1.0)
            alpha = max_alpha * edge
            if alpha > 0.01:
                Color(1, 1, 1, alpha)
                Rectangle(pos=(x0 + i * step_w, ry), size=(step_w + 0.5, th))

    def _sync_controller(self):
        self.ctl.set_fan_speed(int(round(self.fan_pos)))
        self.ctl.set_temperature(round(self.temp_pos, 1))
        self.ctl.set_pm25(self.pm25_pos)
        self.ctl.set_auto_clean(self.clean)
        self.ctl.set_auto_ac(self.auto)
        self.ctl.set_power(self.power)
        self.ctl.set_seat_level(0, self.seats[0])
        self.ctl.set_seat_level(1, self.seats[1])

    def _on_fan_pos(self, *_):
        self.ctl.set_fan_speed(int(round(self.fan_pos)))
        self.redraw()

    def _on_temp_pos(self, *_):
        self.ctl.set_temperature(round(self.temp_pos, 1))
        self.redraw()

    def _on_pm25_pos(self, *_):
        self.ctl.set_pm25(clamp(self.pm25_pos, C.PM25_MIN, C.PM25_MAX))
        self.redraw()

    def replay_startup(self):
        """Replay the staggered multi-layer startup animation matching the ref video."""
        self.power = True
        self.ctl.set_power(True)
        Animation.cancel_all(self, "boot")
        self.boot = 0.0
        Animation(boot=1.0, duration=C.BOOT_FADE_DURATION, t="in_out_cubic").start(self)

    def _animate_fan_to(self, target_fan, duration=None):
        """Smoothly glide the fan slider and linked PM2.5 reading (20..100)."""
        target_fan = clamp(float(target_fan), C.FAN_MIN, C.FAN_MAX)
        target_pm = pm25_from_fan(target_fan, C.FAN_MIN, C.FAN_MAX, C.PM25_MIN, C.PM25_MAX)
        dist = abs(target_fan - self.fan_pos) / max(C.FAN_MAX - C.FAN_MIN, 1)
        dur = duration if duration is not None else max(0.18, C.FAN_SWEEP_DURATION * dist)
        Animation.cancel_all(self, "fan_pos", "pm25_pos")
        Animation(fan_pos=target_fan, duration=dur, t="out_cubic").start(self)
        Animation(pm25_pos=target_pm, duration=dur, t="out_cubic").start(self)

    def _animate_temp_to(self, target_temp, duration=None):
        """Smoothly glide the AC temperature slider across [19.0..28.0°C]."""
        target_temp = round(clamp(float(target_temp), C.TEMP_MIN, C.TEMP_MAX), 1)
        dist = abs(target_temp - self.temp_pos) / max(C.TEMP_MAX - C.TEMP_MIN, 0.1)
        dur = duration if duration is not None else max(0.20, C.TEMP_SWEEP_DURATION * dist)
        Animation.cancel_all(self, "temp_pos")
        Animation(temp_pos=target_temp, duration=dur, t="out_cubic").start(self)

    def start_demo_sequence(self):
        """Optional scripted walkthrough mirroring the reference video timeline."""
        self._stop_demo()
        self.power = True
        self.clean = True
        self.auto = True
        self.seats = [0, 2]
        self.boot = 1.0
        self.fan_pos = 0.0
        self.pm25_pos = 20.0
        self.temp_pos = 22.5
        self._sync_controller()
        self._demo_elapsed = 0.0
        self._demo_event = Clock.schedule_interval(self._tick_demo, 1.0 / C.TARGET_FPS)

    def _stop_demo(self):
        if self._demo_event is not None:
            self._demo_event.cancel()
            self._demo_event = None

    def _tick_demo(self, dt):
        self._demo_elapsed += dt
        t = self._demo_elapsed
        if t < 0.8:
            pass
        elif t < 2.8:
            f = (t - 0.8) / 2.0
            self.fan_pos = 7.0 * f
            self.pm25_pos = pm25_from_fan(self.fan_pos, C.FAN_MIN, C.FAN_MAX, C.PM25_MIN, C.PM25_MAX)
            if self.fan_pos >= 5.5 and self.seats[0] != 2:
                self.seats[0] = 2
                self.ctl.set_seat_level(0, 2)
        elif t < 4.6:
            self.fan_pos = 7.0
            self.pm25_pos = 100.0
        elif t < 8.0:
            f = (t - 4.6) / 3.4
            self.fan_pos = 7.0 - 2.0 * f
            self.pm25_pos = 100.0 - 30.0 * f
        elif t < 10.2:
            f = (t - 8.0) / 2.2
            self.temp_pos = 22.5 + (28.0 - 22.5) * f
        elif t < 12.8:
            f = (t - 10.2) / 2.6
            self.temp_pos = 28.0 - (28.0 - 19.0) * f
        elif t < 15.2:
            f = (t - 12.8) / 2.4
            self.temp_pos = 19.0 + (22.5 - 19.0) * f
        else:
            self.temp_pos = 22.5
            self.fan_pos = 5.0
            self.pm25_pos = 70.0
            self._stop_demo()

    def _transform(self, L):
        w, h = L["w"], L["h"]
        if self.width <= 0 or self.height <= 0:
            return 1.0, 0.0, 0.0
        s = max(min(self.width / w, self.height / h), 1e-6)
        return (
            s,
            self.x + (self.width - w * s) / 2.0,
            self.y + (self.height - h * s) / 2.0,
        )

    def _line(self, p, h, color="FFFFFF", a=1.0, w=1.6):
        """Render a solid, flicker-free polyline via triangle_strip Mesh (immune to GL_LINE
        aliasing and zero-length segment dropout on Raspberry Pi OpenGL ES GPUs).
        """
        if a <= 0.005 or len(p) < 2:
            return
        # Deduplicate consecutive identical points so normals never become NaN
        clean = [(float(p[0][0]), float(p[0][1]))]
        for pt in p[1:]:
            px, py = float(pt[0]), float(pt[1])
            if abs(px - clean[-1][0]) > 1e-3 or abs(py - clean[-1][1]) > 1e-3:
                clean.append((px, py))
        if len(clean) < 2:
            return

        half = max(w, 1.4) * 0.5
        n = len(clean)
        verts = []
        for i, (px, py) in enumerate(clean):
            if i == 0:
                dx, dy = clean[1][0] - px, clean[1][1] - py
            elif i == n - 1:
                dx, dy = px - clean[i - 1][0], py - clean[i - 1][1]
            else:
                dx1, dy1 = px - clean[i - 1][0], py - clean[i - 1][1]
                dx2, dy2 = clean[i + 1][0] - px, clean[i + 1][1] - py
                l1 = (dx1 * dx1 + dy1 * dy1) ** 0.5 or 1.0
                l2 = (dx2 * dx2 + dy2 * dy2) ** 0.5 or 1.0
                dx = dx1 / l1 + dx2 / l2
                dy = dy1 / l1 + dy2 / l2
            length = (dx * dx + dy * dy) ** 0.5
            if length < 1e-5:
                dx, dy, length = 1.0, 0.0, 1.0
            nx, ny = -dy / length, dx / length
            verts.extend([px + nx * half, self._to_y(py + ny * half, h), 0.0, 0.0])
            verts.extend([px - nx * half, self._to_y(py - ny * half, h), 0.0, 0.0])

        Color(*rgb(color, a))
        Mesh(vertices=verts, indices=list(range(2 * n)), mode="triangle_strip")

    def _box(self, x, y, bw, bh, h, color, r=0, a=1.0):
        if a <= 0.005:
            return
        Color(*rgb(color, a))
        RoundedRectangle(pos=(x, self._to_y(y + bh, h)), size=(bw, bh), radius=[r])

    def _quad(self, p, h, tex, a=1.0):
        if a <= 0.005:
            return
        Color(1, 1, 1, a)
        top_y, bot_y = p[0][1], p[2][1]
        span = max(bot_y - top_y, 1e-6)
        v = []
        for x, y in p:
            v.extend([x, self._to_y(y, h), 0.5, (bot_y - y) / span])
        Mesh(vertices=v, indices=[0, 1, 2, 3], mode="triangle_fan", texture=tex)

    def _get_label_tex(self, text, size, bold=False):
        key = (text, int(size), bold)
        tex = self._label_cache.get(key)
        if tex is None:
            kw = {"font_name": C.FONT} if os.path.exists(C.FONT) else {}
            lab = CoreLabel(text=text, font_size=size, bold=bold, **kw)
            lab.refresh()
            tex = lab.texture
            if len(self._label_cache) > 256:
                self._label_cache.clear()
            self._label_cache[key] = tex
        return tex

    def _text(self, s, cx, cy, h, size, color="FFFFFF", a=1.0, bold=False):
        if a <= 0.005:
            return
        tex = self._get_label_tex(s, size, bold=bold)
        tw, th = tex.size
        Color(*rgb(color, a))
        Rectangle(texture=tex, pos=(cx - tw / 2.0, self._to_y(cy, h) - th / 2.0), size=(tw, th))

    def _fan_icon(self, cx, cy, r, h, a=1.0):
        if a <= 0.005:
            return
        PushMatrix()
        Translate(cx, self._to_y(cy, h))
        for _ in range(4):
            Color(1, 1, 1, a)
            Ellipse(pos=(-r * 0.14, r * 0.10), size=(r * 0.62, r * 0.90))
            Ellipse(pos=(-r * 0.42, r * 0.44), size=(r * 0.72, r * 0.52))
            Rotate(angle=90, axis=(0, 0, 1))
        Color(1, 1, 1, a)
        Ellipse(pos=(-r * 0.30, -r * 0.30), size=(r * 0.60, r * 0.60))
        Color(0, 0, 0, 1.0)
        Ellipse(pos=(-r * 0.15, -r * 0.15), size=(r * 0.30, r * 0.30))
        PopMatrix()

    def _seat_icon(self, w, h, cy_offset=0.0, x_shift=0.0, mirror=False, a=1.0):
        if a <= 0.005:
            return

        def mx(x):
            xx = x + x_shift
            return w - xx if mirror else xx

        Color(1, 1, 1, a)
        back_pts = [
            (37.5, 386.0 + cy_offset),
            (41.0, 383.0 + cy_offset),
            (44.5, 385.5 + cy_offset),
            (49.5, 405.0 + cy_offset),
            (43.5, 412.0 + cy_offset),
            (41.5, 410.0 + cy_offset),
        ]
        seat_pts = [
            (43.0, 404.5 + cy_offset),
            (68.5, 404.5 + cy_offset),
            (71.5, 408.5 + cy_offset),
            (68.5, 412.5 + cy_offset),
            (43.5, 412.5 + cy_offset),
        ]
        for poly in (back_pts, seat_pts):
            cx = sum(p[0] for p in poly) / len(poly)
            cy = sum(p[1] for p in poly) / len(poly)
            v = [mx(cx), self._to_y(cy, h), 0, 0]
            for px, py in poly + [poly[0]]:
                v.extend([mx(px), self._to_y(py, h), 0, 0])
            Mesh(vertices=v, indices=list(range(len(v) // 4)), mode="triangle_fan")

    def _handle(self, cx, cy, bw, bh, h, label, font_size, a=1.0):
        if a <= 0.005:
            return
        x, y = cx - bw / 2.0, cy - bh / 2.0
        self._box(x, y, bw, bh, h, "26272E", r=7, a=0.84 * a)
        Color(1, 1, 1, 0.16 * a)
        Line(rounded_rectangle=(x - 1, self._to_y(y + bh + 1, h), bw + 2, bh + 2, 8), width=1.6)
        Color(1, 1, 1, 0.96 * a)
        Line(rounded_rectangle=(x, self._to_y(y + bh, h), bw, bh, 7), width=1.25)
        self._text(label, cx, cy, h, font_size, "FFFFFF", a=a)

    def _draw_glass_frame(self, L, a):
        if a <= 0.005:
            return
        w, h = L["w"], L["h"]
        if L["landscape"]:
            for i in range(14):
                ga = 0.14 * (1.0 - i / 14.0) ** 1.4 * a
                self._horizontal_alpha_line(86, w - 86, 26 + i, h, max_alpha=ga, thickness=1.0, steps=24)
            for i in range(16):
                ga = 0.24 * (1.0 - i / 16.0) ** 1.4 * a
                self._horizontal_alpha_line(60, w - 60, 402 - i, h, max_alpha=ga, thickness=1.0, steps=24)
            top_l = curve((38, 66), (56, 26), (104, 25))
            top_r = curve((w - 104, 25), (w - 56, 26), (w - 38, 66))
            self._line(top_l + top_r, h, "FFFFFF", a=0.82 * a, w=1.4)
            self._line([(0, 102), (38, 66)], h, "FFFFFF", a=0.22 * a, w=1.1)
            self._line([(w - 38, 66), (w, 102)], h, "FFFFFF", a=0.22 * a, w=1.1)

            bot_l = curve((0, 368), (28, 401), (72, 402))
            bot_r = curve((w - 72, 402), (w - 28, 401), (w, 368))
            self._line(bot_l + bot_r, h, "FFFFFF", a=0.84 * a, w=1.4)
        else:
            for i in range(18):
                ga = 0.15 * (1.0 - i / 18.0) ** 1.4 * a
                self._horizontal_alpha_line(46, 434, 48 + i, h, max_alpha=ga, thickness=1.0, steps=20)
            for i in range(20):
                ga = 0.25 * (1.0 - i / 20.0) ** 1.4 * a
                self._horizontal_alpha_line(22, 458, 691 - i, h, max_alpha=ga, thickness=1.0, steps=20)

            top_left = curve((22, 92), (38, 48), (74, 47))
            top_right = curve((406, 47), (442, 48), (458, 92))
            self._line(top_left + top_right, h, "FFFFFF", a=0.82 * a, w=1.4)
            self._line([(0, 128), (22, 92)], h, "FFFFFF", a=0.22 * a, w=1.1)
            self._line([(458, 92), (480, 128)], h, "FFFFFF", a=0.22 * a, w=1.1)

            bot_left = curve((0, 660), (20, 691), (48, 692))
            bot_right = curve((432, 692), (460, 691), (480, 660))
            self._line(bot_left + bot_right, h, "FFFFFF", a=0.84 * a, w=1.4)

    def _draw_seat_panels(self, L, frame_a, controls_a, labels_a):
        w, h = L["w"], L["h"]
        is_land = L["landscape"]
        for side in (0, 1):
            mirror = side == 1

            def mx(x):
                return w - x if mirror else x

            if is_land:
                panel = (
                    [(0, 178)]
                    + curve((94, 178), (108, 178), (112, 194))
                    + curve((138, 316), (141, 330), (126, 332))
                    + [(0, 332)]
                )
                cy_off = -146.0
                x_shift = 28.0
                sq_x = w - 34 if mirror else 18
                sq_size = 16
                sq_ys = (288, 250, 212)
            else:
                panel = (
                    [(0, 338)]
                    + curve((62, 338), (73, 338), (76, 350))
                    + curve((98, 452), (100, 463), (88, 464))
                    + [(0, 464)]
                )
                cy_off = 0.0
                x_shift = 0.0
                sq_x = w - 25 if mirror else 12
                sq_size = 13
                sq_ys = (423, 393, 363)

            self._line([(mx(x), y) for x, y in panel], h, "FFFFFF", a=0.78 * frame_a, w=1.6)
            self._seat_icon(w, h, cy_offset=cy_off, x_shift=x_shift, mirror=mirror, a=labels_a)

            for idx, sq_y in enumerate(sq_ys):
                active = idx < self.seats[side]
                if active:
                    self._box(sq_x - 2, sq_y - 2, sq_size + 4, sq_size + 4, h, "0A63F5", r=4, a=0.28 * labels_a)
                self._box(
                    sq_x,
                    sq_y,
                    sq_size,
                    sq_size,
                    h,
                    "0A63F5" if active else "2C2C2C",
                    r=2.5 if is_land else 2.0,
                    a=labels_a if active else controls_a,
                )

    def _draw_bottom_bar(self, L, controls_a, labels_a):
        w, h = L["w"], L["h"]
        bar_y = L["bar_y"]
        d1, d2 = L["btn_div1"], L["btn_div2"]
        c_left, c_mid, c_right = L["btn_centers"]
        led_y, txt_y = L["btn_led_y"], L["btn_txt_y"]

        self._horizontal_alpha_line(18, w - 18, bar_y, h, max_alpha=0.85 * labels_a, thickness=1.1, steps=28)
        for dx in (d1, d2):
            self._line([(dx, bar_y + 4), (dx, h - 14)], h, "FFFFFF", a=0.72 * labels_a, w=1.1)

        led_w = 56 if L["landscape"] else 46
        for cx, active in ((c_left, self.clean), (c_right, self.auto)):
            if active:
                self._box(cx - led_w / 2.0 - 2, led_y - 2, led_w + 4, 9, h, "10FF14", r=4, a=0.24 * labels_a)
            self._box(cx - led_w / 2.0, led_y, led_w, 5, h, "10FF14" if active else "444444", r=2, a=labels_a)

        self._text("AUTO CLEAN", c_left, txt_y, h, 14 if L["landscape"] else 13, "FFFFFF", a=(0.94 if self.clean else 0.65) * labels_a)
        power_label = "OFF" if self.power else "ON"
        power_alpha = max(0.65 if not self.power else 0.0, 0.96 * max(controls_a * 0.55, labels_a))
        self._text(power_label, c_mid, txt_y, h, 16 if L["landscape"] else 15, "FFFFFF", a=power_alpha)
        self._text("AUTO AC", c_right, txt_y, h, 14 if L["landscape"] else 13, "FFFFFF", a=(0.94 if self.auto else 0.65) * labels_a)

    def redraw(self, *_):
        L = self._layout()
        w, h = L["w"], L["h"]
        s, ox, oy = self._transform(L)
        frame_a, controls_a, labels_a = boot_layer_alphas(self.boot)

        self.canvas.clear()
        with self.canvas:
            Color(0, 0, 0, 1)
            Rectangle(pos=self.pos, size=self.size)

            PushMatrix()
            Translate(ox, oy, 0)
            Scale(s, s, 1)

            # Stage 1: outer glass frame arches & glows
            self._draw_glass_frame(L, frame_a)

            # Stage 3: PM 2.5 readout (strictly clamped within 20..100)
            pm = int(round(clamp(self.pm25_pos, C.PM25_MIN, C.PM25_MAX)))
            pm_hex = pm25_color_hex(pm, power=self.power, good_max=C.PM25_GOOD_MAX)
            self._text("PM 2.5", L["pm_cx"], L["pm_y"], h, L["pm_size"], "FFFFFF", a=labels_a)
            self._text(str(pm), L["pm_cx"], L["pm_val_y"], h, L["pm_size"], pm_hex, a=labels_a, bold=True)

            # Seat panels
            self._draw_seat_panels(L, frame_a, controls_a, labels_a)

            # Fan slider bar (Stage 1), icons & smooth handle (Stage 2)
            fcx = L["fan_cx"]
            ft, fb = L["fan_bar_top"], L["fan_bar_bot"]
            ftw, fbw = L["fan_bar_tw"] / 2.0, L["fan_bar_bw"] / 2.0
            self._quad([(fcx - ftw, ft), (fcx + ftw, ft), (fcx + fbw, fb), (fcx - fbw, fb)], h, self.fan_tex, a=frame_a)
            hx, hy, hr = L["fan_hi_icon"]
            lx, ly, lr = L["fan_lo_icon"]
            self._fan_icon(hx, hy, hr, h, a=controls_a)
            self._fan_icon(lx, ly, lr, h, a=controls_a)
            fy = y_from_value(self.fan_pos, L["fan_top"], L["fan_bot"], C.FAN_MIN, C.FAN_MAX)
            fhw, fhh, fhs = L["fan_handle"]
            self._handle(fcx, fy, fhw, fhh, h, str(int(round(self.fan_pos))), fhs, a=controls_a)

            # Temperature slider bar (Stage 1), chevrons & handle (Stage 2)
            tcx = L["temp_cx"]
            tt, tb = L["temp_bar_top"], L["temp_bar_bot"]
            thw = L["temp_bar_w"] / 2.0
            self._quad([(tcx - thw, tt), (tcx + thw, tt), (tcx + thw, tb), (tcx - thw, tb)], h, self.temp_tex, a=frame_a)
            self._line([(tcx - 20, L["temp_hi_y"] + 8), (tcx, L["temp_hi_y"] - 8), (tcx + 20, L["temp_hi_y"] + 8)], h, "B50A18", a=0.95 * controls_a, w=1.7)
            self._line([(tcx - 20, L["temp_lo_y"] - 8), (tcx, L["temp_lo_y"] + 8), (tcx + 20, L["temp_lo_y"] - 8)], h, "1428C8", a=0.95 * controls_a, w=1.7)
            ty = y_from_value(self.temp_pos, L["temp_top"], L["temp_bot"], C.TEMP_MIN, C.TEMP_MAX)
            thw_b, thh_b, ths_b = L["temp_handle"]
            self._handle(tcx, ty, thw_b, thh_b, h, format_temp(self.temp_pos), ths_b, a=controls_a)

            # Bottom control bar (Stage 3 + persistent wake ON label when powered off)
            self._draw_bottom_bar(L, controls_a, labels_a)

            PopMatrix()

    def _can_tap(self, key, cooldown=None):
        now = time.monotonic()
        wait = self._tap_cooldown if cooldown is None else cooldown
        last = self._last_tap_ts.get(key, 0.0)
        if now - last < wait:
            return False
        self._last_tap_ts[key] = now
        return True

    def _release_slider(self):
        self._active_touch_uid = None
        self._active_slider = None

    def press_button(self, name):
        self._stop_demo()
        if name == "power":
            if not self._can_tap("power", self._power_cooldown):
                return
            self._release_slider()
            Animation.cancel_all(self, "boot", "fan_pos", "temp_pos", "pm25_pos")
            self.power = not self.power
            self.ctl.set_power(self.power)
            if self.power:
                Animation(boot=1.0, duration=C.BOOT_FADE_DURATION, t="in_out_cubic").start(self)
            else:
                Animation(boot=0.0, duration=C.POWER_FADE_DURATION, t="out_quad").start(self)
            self.redraw()
        elif name == "clean":
            if not self._can_tap("clean"):
                return
            # Toggle AUTO CLEAN state & LED indicator only (no fan/PM2.5 change)
            self.clean = not self.clean
            self.ctl.set_auto_clean(self.clean)
            self.redraw()
        elif name == "auto":
            if not self._can_tap("auto"):
                return
            # Toggle AUTO AC state & LED indicator only (no temperature change)
            self.auto = not self.auto
            self.ctl.set_auto_ac(self.auto)
            self.redraw()

    def _ref(self, touch, L):
        s, ox, oy = self._transform(L)
        return (touch.x - ox) / s, L["h"] - (touch.y - oy) / s

    def _slide(self, name, y, L):
        if not self.power:
            return
        if name == "fan":
            pos = float_from_y(y, L["fan_top"], L["fan_bot"], C.FAN_MIN, C.FAN_MAX)
            self.fan_pos = pos
            self.pm25_pos = pm25_from_fan(pos, C.FAN_MIN, C.FAN_MAX, C.PM25_MIN, C.PM25_MAX)
        else:
            pos = float_from_y(y, L["temp_top"], L["temp_bot"], C.TEMP_MIN, C.TEMP_MAX)
            self.temp_pos = round(pos, 1)

    def _bottom_button_at(self, x, y, L):
        """Return 'clean', 'power', 'auto', or None — strictly inside the visible button bounds."""
        if L["landscape"]:
            boxes = {
                "clean": (74.0, 426.0, 192.0, 470.0),
                "power": (362.0, 438.0, 438.0, 474.0),
                "auto": (618.0, 426.0, 716.0, 470.0),
            }
        else:
            boxes = {
                "clean": (28.0, 744.0, 132.0, 786.0),
                "power": (208.0, 754.0, 272.0, 788.0),
                "auto": (357.0, 744.0, 443.0, 786.0),
            }
        for name, (x0, y0, x1, y1) in boxes.items():
            if x0 <= x <= x1 and y0 <= y <= y1:
                return name
        return None

    def _seat_panel_side(self, x, y, L):
        """Return 0 (left), 1 (right), or None — matching the sloped visible seat panel border."""
        w = L["w"]
        if L["landscape"]:
            if not (178.0 <= y <= 332.0):
                return None
            # Sloped outer edge: x=112 at y=194 -> x=138 at y=316
            edge_x = 112.0 + clamp((y - 194.0) / (316.0 - 194.0), 0.0, 1.0) * (138.0 - 112.0)
        else:
            if not (338.0 <= y <= 464.0):
                return None
            # Sloped outer edge: x=76 at y=350 -> x=98 at y=452
            edge_x = 76.0 + clamp((y - 350.0) / (452.0 - 350.0), 0.0, 1.0) * (98.0 - 76.0)
        if 0.0 <= x <= edge_x:
            return 0
        if w - edge_x <= x <= w:
            return 1
        return None

    def on_touch_down(self, touch):
        # Ignore scroll events and non-primary mouse buttons
        if getattr(touch, "is_mouse_scrolling", False):
            return False
        if "button" in touch.profile and touch.button not in ("left", None):
            return False

        L = self._layout()
        x, y = self._ref(touch, L)

        # Standby: only tapping directly on the visible center ON button responds
        btn = self._bottom_button_at(x, y, L)
        if not self.power:
            if btn == "power":
                self.press_button("power")
            return True

        # Strict bottom control buttons (clicking outside the button itself does nothing)
        if btn is not None:
            self.press_button(btn)
            return True

        # Ignore extra fingers while another touch owns a slider drag
        if self._active_touch_uid is not None and self._active_touch_uid != touch.uid:
            return True

        fcx, tcx = L["fan_cx"], L["temp_cx"]
        _, fhi_y, fhi_r = L["fan_hi_icon"]
        _, flo_y, flo_r = L["fan_lo_icon"]
        fhw, _, _ = L["fan_handle"]
        thw_b, _, _ = L["temp_handle"]

        # Upper (big) fan icon -> smooth glide to highest (7) & PM2.5 -> 100
        if abs(x - fcx) <= fhi_r + 8 and abs(y - fhi_y) <= fhi_r + 8:
            if self._can_tap("fan_hi", 0.25):
                self._stop_demo()
                self._animate_fan_to(C.FAN_MAX, duration=C.FAN_SWEEP_DURATION)
            return True

        # Lower (small) fan icon -> smooth return to default (0) & PM2.5 -> 20
        if abs(x - fcx) <= flo_r + 10 and abs(y - flo_y) <= flo_r + 10:
            if self._can_tap("fan_lo", 0.25):
                self._stop_demo()
                self._animate_fan_to(C.FAN_DEFAULT, duration=C.FAN_SWEEP_DURATION)
            return True

        # Temperature UP chevron (^) -> smooth glide all the way up to max (28.0°C)
        if abs(x - tcx) <= 28 and abs(y - L["temp_hi_y"]) <= 16:
            if self._can_tap("temp_hi", 0.25):
                self._stop_demo()
                self._animate_temp_to(C.TEMP_MAX)
            return True

        # Temperature DOWN chevron (v) -> smooth glide all the way down to min (19.0°C)
        if abs(x - tcx) <= 28 and abs(y - L["temp_lo_y"]) <= 16:
            if self._can_tap("temp_lo", 0.25):
                self._stop_demo()
                self._animate_temp_to(C.TEMP_MIN)
            return True

        # Sliders (tight to visible handle width & vertical bar range)
        if L["fan_bar_top"] <= y <= L["fan_bar_bot"] and abs(x - fcx) <= fhw * 0.5 + 2:
            self._stop_demo()
            Animation.cancel_all(self, "fan_pos", "pm25_pos")
            self._active_touch_uid = touch.uid
            self._active_slider = "fan"
            touch.grab(self)
            touch.ud["slider"] = "fan"
            self._slide("fan", y, L)
            return True

        if L["temp_bar_top"] <= y <= L["temp_bar_bot"] and abs(x - tcx) <= thw_b * 0.5 + 2:
            self._stop_demo()
            Animation.cancel_all(self, "temp_pos")
            self._active_touch_uid = touch.uid
            self._active_slider = "temp"
            touch.grab(self)
            touch.ud["slider"] = "temp"
            self._slide("temp", y, L)
            return True

        # PM 2.5 readout (strictly on the text/number area)
        if abs(x - L["pm_cx"]) <= 46 and L["pm_y"] - 18 <= y <= L["pm_val_y"] + 18:
            if self._can_tap("pm25", 0.35):
                self._stop_demo()
                target_fan = C.FAN_DEFAULT if self.pm25_pos >= 80 else C.FAN_MAX
                self._animate_fan_to(target_fan, duration=C.FAN_SWEEP_DURATION)
            return True

        # Side seat ventilation panels (strictly inside the sloped visible outline)
        side = self._seat_panel_side(x, y, L)
        if side is not None:
            if self._can_tap(f"seat_{side}", 0.25):
                self.seats[side] = (self.seats[side] + 1) % 4
                self.ctl.set_seat_level(side, self.seats[side])
                self.redraw()
            return True

        return False

    def on_touch_move(self, touch):
        if touch.grab_current is not self or touch.uid != self._active_touch_uid:
            return False
        L = self._layout()
        self._slide(touch.ud["slider"], self._ref(touch, L)[1], L)
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return False
        name = touch.ud.get("slider")
        touch.ungrab(self)
        if touch.uid == self._active_touch_uid:
            self._release_slider()
            if name == "fan" and self.power:
                self._animate_fan_to(int(round(self.fan_pos)), duration=0.14)
        return True
