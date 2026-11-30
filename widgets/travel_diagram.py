import math
import tkinter as tk
from theme import COLORS, FONTS


class TravelDiagramWidget(tk.Frame):
    def __init__(
        self,
        parent,
        max_travel: float = 25.0,
        lower_margin: float = 2.0,
        upper_margin: float = 2.0,
        screw_pos: float = 2.0,
        center: float = 12.5,
        amplitude_pp: float = 10.0,
        profile: str = "linear",
        width: int = 440,
        height: int = 260,
    ):
        super().__init__(parent, bg=COLORS["card"])

        self.max_travel = max_travel
        self.lower_margin = lower_margin
        self.upper_margin = upper_margin
        self.screw_pos = screw_pos
        self.center = center
        self.amplitude_pp = amplitude_pp
        self.profile = profile

        self.canvas = tk.Canvas(
            self,
            width=width,
            height=height,
            bg=COLORS["surface"],
            highlightbackground=COLORS["card_border"],
            highlightthickness=1,
        )
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _e: self.redraw())

    def update_values(
        self,
        *,
        lower_margin: float | None = None,
        upper_margin: float | None = None,
        screw_pos: float | None = None,
        center: float | None = None,
        amplitude_pp: float | None = None,
        profile: str | None = None,
    ):
        if lower_margin is not None:
            self.lower_margin = lower_margin
        if upper_margin is not None:
            self.upper_margin = upper_margin
        if screw_pos is not None:
            self.screw_pos = screw_pos
        if center is not None:
            self.center = center
        if amplitude_pp is not None:
            self.amplitude_pp = amplitude_pp
        if profile is not None:
            self.profile = profile
        self.redraw()

    def _wave_offset(self, phase: float) -> float:
        p = phase % 1.0
        if self.profile == "sine":
            return math.sin(2.0 * math.pi * p)

        # Half-cycle progress u in [0, 1] for forward stroke, [1, 2] for return stroke
        half = p * 2.0
        u = half if half < 1.0 else 2.0 - half

        if self.profile == "trapezoid_vel":
            # Trapezoidal velocity profile: 0.25 accel, 0.50 coast, 0.25 decel
            # Normalized area = 0.75
            if u < 0.25:
                s = (2.0 * u * u) / 0.75
            elif u < 0.75:
                s = (0.125 + (u - 0.25)) / 0.75
            else:
                rem = 1.0 - u
                s = 1.0 - (2.0 * rem * rem) / 0.75
            return -1.0 + 2.0 * s

        # Straight-line triangle wave
        return -1.0 + 2.0 * u

    def redraw(self):
        c = self.canvas
        c.delete("all")

        w = max(c.winfo_width(), 280)
        h = max(c.winfo_height(), 200)

        pad_l = 22
        pad_r = 46  # extra room on right for 2x screw head
        pad_t = 24
        pad_b = 34

        plot_w = w - pad_l - pad_r
        top_y = pad_t
        bot_y = h - pad_b
        mid_y = (top_y + bot_y) / 2.0

        def mm_to_x(mm: float) -> float:
            clamped = max(0.0, min(self.max_travel, mm))
            return pad_l + (1.0 - clamped / self.max_travel) * plot_w

        abs_low_limit = self.screw_pos + self.lower_margin
        abs_up_limit = self.max_travel - self.upper_margin

        x_max = mm_to_x(self.max_travel)
        x_zero = mm_to_x(0.0)
        x_low = mm_to_x(abs_low_limit)
        x_up = mm_to_x(abs_up_limit)
        x_screw = mm_to_x(self.screw_pos)
        x_center = mm_to_x(self.center)

        half_amp = self.amplitude_pp / 2.0
        peak_low_mm = self.center - half_amp
        peak_high_mm = self.center + half_amp
        x_peak_low = mm_to_x(peak_low_mm)
        x_peak_high = mm_to_x(peak_high_mm)

        out_of_bounds = (
            peak_low_mm < abs_low_limit
            or peak_high_mm > abs_up_limit
            or abs_low_limit >= abs_up_limit
        )
        wave_color = "#D10000" if out_of_bounds else "#4EA8DE"
        peak_color = "#D10000" if out_of_bounds else "#FFBF00"

        # 1. Margin keep-out zones
        c.create_rectangle(x_max, top_y, x_up, bot_y, fill="#2A1C1C", outline="")
        c.create_rectangle(x_low, top_y, x_zero, bot_y, fill="#2A1C1C", outline="")

        c.create_line(x_up, top_y, x_up, bot_y, fill="#8B0000", width=1)
        c.create_line(x_low, top_y, x_low, bot_y, fill="#8B0000", width=1)
        c.create_text(x_up, top_y - 10, text=f"Up {abs_up_limit:.1f}", fill=COLORS["text_muted"], font=FONTS["small"])
        c.create_text(x_low, top_y - 10, text=f"Low {abs_low_limit:.1f}", fill=COLORS["text_muted"], font=FONTS["small"])

        # 2. Center line & peak-to-peak envelope
        c.create_rectangle(x_peak_high, top_y, x_peak_low, bot_y, fill="#222A33", outline="")
        c.create_line(x_center, top_y, x_center, bot_y, fill=COLORS["text_muted"], dash=(4, 3), width=1)
        c.create_line(x_peak_low, top_y, x_peak_low, bot_y, fill=peak_color, dash=(2, 2), width=1)
        c.create_line(x_peak_high, top_y, x_peak_high, bot_y, fill=peak_color, dash=(2, 2), width=1)
        c.create_text(x_center, top_y - 10, text=f"C {self.center:.1f}", fill=COLORS["text"], font=FONTS["small"])

        # 3. Vertically propagating waveform
        steps = 160
        cycles = 1.5
        pts = []
        for i in range(steps + 1):
            t = i / steps
            y = top_y + 4 + t * (bot_y - top_y - 8)
            mm = self.center + half_amp * self._wave_offset(t * cycles)
            pts.extend((mm_to_x(mm), y))
        c.create_line(*pts, fill=wave_color, width=2)

        # 4. Physical screw extending Right -> Left from 0 mm (2x scale)
        shaft_half_h = 12
        head_half_h = 26
        head_w = 24

        c.create_rectangle(
            x_zero + 2, mid_y - head_half_h, x_zero + 2 + head_w, mid_y + head_half_h,
            fill="#555555", outline="#777777", width=1
        )
        for ty in range(int(mid_y - head_half_h + 4), int(mid_y + head_half_h - 3), 5):
            c.create_line(x_zero + 5, ty, x_zero + head_w - 1, ty, fill="#333333", width=2)

        if x_screw < x_zero:
            c.create_rectangle(
                x_screw, mid_y - shaft_half_h, x_zero, mid_y + shaft_half_h,
                fill="#7A7A7A", outline="#9A9A9A", width=1
            )
            tx = x_zero - 6
            while tx > x_screw + 4:
                c.create_line(tx, mid_y - shaft_half_h, tx - 4, mid_y + shaft_half_h, fill="#444444", width=2)
                tx -= 8

        c.create_line(x_screw, mid_y - 26, x_screw, mid_y + 26, fill="#E1E1E1", width=2)
        c.create_text(
            x_screw, mid_y - 34,
            text=f"Screw {self.screw_pos:.1f}",
            fill=COLORS["text"], font=FONTS["small"]
        )

        # 5. Track border & Right-to-Left X-axis (25 -> 0 mm)
        c.create_rectangle(x_max, top_y, x_zero, bot_y, outline=COLORS["card_border"], width=1)

        for mm in range(int(self.max_travel) + 1):
            x = mm_to_x(mm)
            is_major = (mm % 5 == 0)
            tick_h = 6 if is_major else 3
            c.create_line(x, bot_y, x, bot_y + tick_h, fill=COLORS["text_muted"])
            if is_major:
                label = f"{mm} mm" if mm == 0 else str(mm)
                c.create_text(x, bot_y + 16, text=label, fill=COLORS["text_muted"], font=FONTS["small"])