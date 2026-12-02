import tkinter as tk
from tkinter import messagebox
import threading
from typing import Callable
from theme import COLORS, FONTS
from .tooltip import Tooltip


class EStopWidget(tk.Frame):
    def __init__(
        self,
        parent,
        on_estop: Callable[[], None] | None = None,
        on_eestop: Callable[[], None] | None = None,
        on_reset: Callable[[], None] | None = None,
        on_state_change: Callable[[str], None] | None = None,
    ):
        super().__init__(parent, bg=COLORS["card"])

        self.on_estop = on_estop
        self.on_eestop = on_eestop
        self.on_reset = on_reset
        self.on_state_change = on_state_change
        self._tripped = False

        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)

        # 1. Large primary ESTOP (pulse hold)
        self.btn_estop = tk.Button(
            self,
            text="ESTOP",
            font=("Segoe UI", 13, "bold"),
            bg="#9E1B1B",
            fg="#FFFFFF",
            activebackground="#C62828",
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground="#D32F2F",
            cursor="hand2",
            command=self._trigger_estop,
        )
        self.btn_estop.grid(row=0, column=0, columnspan=2, sticky="ew", ipady=10, pady=(0, 8))
        Tooltip(self.btn_estop, "Freeze step pulses immediately.\nKeeps motor holding torque engaged.")

        # 2. Smaller RESET button (always visible, disabled until tripped)
        self.btn_reset = tk.Button(
            self,
            text="RESET",
            font=FONTS["btn"],
            bg=COLORS["surface"],
            fg=COLORS["text"],
            activebackground=COLORS["surface_hover"],
            activeforeground=COLORS["text"],
            disabledforeground="#555555",
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["card_border"],
            state="disabled",
            command=self._trigger_reset,
        )
        self.btn_reset.grid(row=1, column=0, sticky="nsew", padx=(0, 6), ipady=4)
        Tooltip(self.btn_reset, "Clear ESTOP / POWER OFF fault state\nand return controller to PARKED.")

        # 3. Small POWER OFF (EESTOP) framed in a diagonal hazard border
        self._hazard_frame = tk.Canvas(
            self,
            bg="#181818",
            highlightthickness=0,
            bd=0,
            height=34,
            width=115,
        )
        self._hazard_frame.grid(row=1, column=1, sticky="nsew")

        self.btn_eestop = tk.Button(
            self._hazard_frame,
            text="POWER OFF",
            font=("Segoe UI", 9, "bold"),
            bg="#261414",
            fg="#FF6B6B",
            activebackground="#7F0000",
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            highlightthickness=0,
            cursor="hand2",
            command=self._trigger_eestop,
        )
        self._btn_window = self._hazard_frame.create_window(4, 4, window=self.btn_eestop, anchor="nw")
        self._hazard_frame.bind("<Configure>", self._draw_hazard_border)
        Tooltip(self.btn_eestop, "Cut stepper driver power immediately.\nStage returns to 0 mm under spring force.\nUse only in emergencies.")

    def _draw_hazard_border(self, event=None):
        c = self._hazard_frame
        c.delete("stripe")

        w = max(c.winfo_width(), 60)
        h = max(c.winfo_height(), 28)
        border = 4

        c.create_rectangle(0, 0, w, h, fill="#D4A017", outline="", tags="stripe")

        step = 10
        for x in range(-h, w + h, step):
            c.create_polygon(
                x, h,
                x + 5, h,
                x + 5 + h, 0,
                x + h, 0,
                fill="#141414",
                outline="",
                tags="stripe",
            )

        inner_w = max(10, w - border * 2)
        inner_h = max(10, h - border * 2)
        c.coords(self._btn_window, border, border)
        c.itemconfigure(self._btn_window, width=inner_w, height=inner_h)

    def set_reset_enabled(self, enabled: bool):
        self._tripped = enabled
        self.btn_reset.configure(
            state="normal" if enabled else "disabled",
            bg="#2B3A2E" if enabled else COLORS["surface"],
            highlightbackground="#4CAF50" if enabled else COLORS["card_border"],
        )

    def _dispatch(self, label: str, fn: Callable[[], None] | None, post_ui: Callable[[], None]):
        if fn is None:
            post_ui()
            return

        def worker():
            try:
                fn()
                self.after(0, post_ui)
            except Exception as exc:
                self.after(0, lambda err=exc: messagebox.showerror(f"{label} Error", str(err), parent=self))

        threading.Thread(target=worker, daemon=True).start()

    def _trigger_estop(self):
        def done():
            self.set_reset_enabled(True)
            if self.on_state_change:
                self.on_state_change("ESTOP")

        self._dispatch("ESTOP", self.on_estop, done)

    def _trigger_eestop(self):
        def done():
            self.set_reset_enabled(True)
            if self.on_state_change:
                self.on_state_change("EESTOP")

        self._dispatch("POWER OFF", self.on_eestop, done)

    def _trigger_reset(self):
        def done():
            self.set_reset_enabled(False)
            if self.on_state_change:
                self.on_state_change("PARKED")

        self._dispatch("RESET", self.on_reset, done)