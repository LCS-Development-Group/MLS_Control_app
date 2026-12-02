import tkinter as tk
from tkinter import messagebox
import threading
from typing import Callable
from theme import COLORS, FONTS
from .tooltip import Tooltip


STATE_STYLES: dict[str, tuple[str, str]] = {
    "PARKED":      ("#8E8E93", "Stage resting at screw"),
    "PARKING":     ("#FFBF00", "Returning stage to screw"),
    "POSITIONING": ("#FFBF00", "Calibrating & moving to center"),
    "IDLE":        ("#4CAF50", "Holding at center"),
    "OSC_START":   ("#4EA8DE", "Ramping up swinging"),
    "OSCILATING":  ("#4EA8DE", "Swinging"),
    "ESTOP":       ("#D32F2F", "ESTOP Pulse-hold"),
    "EESTOP":      ("#D32F2F", "Driver power cut"),
}


class ControlWidget(tk.Frame):
    def __init__(
        self,
        parent,
        on_start_procedure: Callable[[], str | None] | None = None,
        on_stop_procedure: Callable[[], str | None] | None = None,
        on_pick_up: Callable[[], str | None] | None = None,
        on_park: Callable[[], str | None] | None = None,
        on_start_osc: Callable[[], str | None] | None = None,
        on_stop_osc: Callable[[], str | None] | None = None,
        initial_state: str = "PARKED",
    ):
        super().__init__(parent, bg=COLORS["card"])

        self.on_start_procedure = on_start_procedure
        self.on_stop_procedure = on_stop_procedure
        self.on_pick_up = on_pick_up
        self.on_park = on_park
        self.on_start_osc = on_start_osc
        self.on_stop_osc = on_stop_osc

        self._state = initial_state.upper()
        self._busy = False

        self.columnconfigure(0, weight=1)

        # Row 0: Header bar with State Readout + Advanced checkbox
        top_row = tk.Frame(self, bg=COLORS["card"])
        top_row.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        self.lbl_dot = tk.Label(
            top_row,
            text="●",
            font=("Segoe UI", 11, "bold"),
            bg=COLORS["card"],
            fg="#8E8E93",
        )
        self.lbl_dot.pack(side="left", padx=(0, 6))

        self.lbl_state = tk.Label(
            top_row,
            text=self._state,
            font=("Segoe UI", 11, "bold"),
            bg=COLORS["card"],
            fg=COLORS["text"],
        )
        self.lbl_state.pack(side="left")

        self.lbl_desc = tk.Label(
            top_row,
            text="",
            font=FONTS["small"],
            bg=COLORS["card"],
            fg=COLORS["text_muted"],
        )
        self.lbl_desc.pack(side="left", padx=(10, 0))

        self.adv_var = tk.BooleanVar(value=False)
        self.chk_advanced = tk.Checkbutton(
            top_row,
            text="Manual control",
            variable=self.adv_var,
            font=FONTS["small"],
            bg=COLORS["card"],
            fg=COLORS["text_muted"],
            activebackground=COLORS["card"],
            activeforeground=COLORS["text"],
            selectcolor=COLORS["surface"],
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            command=self._on_mode_toggle,
        )
        self.chk_advanced.pack(side="right")
        Tooltip(self.chk_advanced, "Switch between automated procedure\nand separate Pick Up / Oscillation steps")

        # Row 1: Action container (swaps between Procedure and Manual modes)
        self._action_area = tk.Frame(self, bg=COLORS["card"])
        self._action_area.grid(row=1, column=0, sticky="nsew")
        self._action_area.columnconfigure(0, weight=1)
        self._action_area.columnconfigure(1, weight=1)

        # --- Simple Mode Button ---
        self.btn_procedure = tk.Button(
            self._action_area,
            text="START PROCEDURE",
            font=("Segoe UI", 10, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
            activebackground=COLORS["surface_hover"],
            activeforeground=COLORS["text"],
            disabledforeground="#555555",
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["card_border"],
            command=self._handle_procedure_click,
        )
        Tooltip(self.btn_procedure, "Run automated sequence:\nPick Up -> Calibrate -> Center -> Oscillate")

        # --- Advanced Mode Buttons (mutually interlocked) ---
        self.btn_stage = tk.Button(
            self._action_area,
            text="PICK UP",
            font=("Segoe UI", 10, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
            activebackground=COLORS["surface_hover"],
            activeforeground=COLORS["text"],
            disabledforeground="#555555",
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["card_border"],
            command=self._handle_stage_click,
        )
        Tooltip(self.btn_stage, "Pick Up or Park")

        self.btn_osc = tk.Button(
            self._action_area,
            text="START OSC",
            font=("Segoe UI", 10, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
            activebackground=COLORS["surface_hover"],
            activeforeground=COLORS["text"],
            disabledforeground="#555555",
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["card_border"],
            command=self._handle_osc_click,
        )
        Tooltip(self.btn_osc, "Start or stop oscillation\n(requires stage to be in IDLE)")

        self._on_mode_toggle()
        self.set_state(self._state)

    def _on_mode_toggle(self):
        self.btn_procedure.grid_forget()
        self.btn_stage.grid_forget()
        self.btn_osc.grid_forget()

        if self.adv_var.get():
            self.btn_stage.grid(row=0, column=0, sticky="nsew", padx=(0, 6), ipady=10)
            self.btn_osc.grid(row=0, column=1, sticky="nsew", padx=(6, 0), ipady=10)
        else:
            self.btn_procedure.grid(row=0, column=0, columnspan=2, sticky="nsew", ipady=10)

        self._refresh_buttons()

    def set_state(self, new_state: str):
        self._state = new_state.upper()
        color, desc = STATE_STYLES.get(self._state, ("#8E8E93", ""))
        self.lbl_dot.configure(fg=color)
        self.lbl_state.configure(text=self._state)
        self.lbl_desc.configure(text=f"— {desc}" if desc else "")
        self._refresh_buttons()

    def _style_btn(self, btn: tk.Button, text: str, enabled: bool, accent: str | None = None):
        if not enabled or self._busy:
            btn.configure(
                text=text,
                state="disabled",
                bg=COLORS["surface"],
                highlightbackground=COLORS["card_border"],
            )
            return

        if accent == "green":
            bg, border = "#2B3A2E", "#4CAF50"
        elif accent == "amber":
            bg, border = "#3A3222", "#D4A017"
        elif accent == "blue":
            bg, border = "#1F3140", "#4EA8DE"
        else:
            bg, border = COLORS["surface"], COLORS["card_border"]

        btn.configure(
            text=text,
            state="normal",
            bg=bg,
            highlightbackground=border,
        )

    def _refresh_buttons(self):
        st = self._state

        # 1. Procedure button logic
        if st == "PARKED":
            self._style_btn(self.btn_procedure, "START PROCEDURE", True, accent="green")
        elif st in ("IDLE", "OSCILATING", "OSC_START"):
            self._style_btn(self.btn_procedure, "STOP PROCEDURE", True, accent="amber")
        else:
            self._style_btn(self.btn_procedure, "START PROCEDURE", False)

        # 2. Stage Pick Up / Park logic (only valid in PARKED or IDLE)
        if st == "PARKED":
            self._style_btn(self.btn_stage, "PICK UP", True, accent="blue")
        elif st == "IDLE":
            self._style_btn(self.btn_stage, "PARK", True, accent="amber")
        else:
            label = "PARK" if st in ("OSCILATING", "OSC_START", "PARKING") else "PICK UP"
            self._style_btn(self.btn_stage, label, False)

        # 3. Oscillation Start / Stop logic (only valid in IDLE or OSCILATING)
        if st == "IDLE":
            self._style_btn(self.btn_osc, "START OSC", True, accent="green")
        elif st in ("OSCILATING", "OSC_START"):
            self._style_btn(self.btn_osc, "STOP OSC", True, accent="amber")
        else:
            self._style_btn(self.btn_osc, "START OSC", False)

    def _dispatch(
        self,
        label: str,
        fn: Callable[[], str | None] | None,
        fallback_state: str,
    ):
        if self._busy:
            return

        if fn is None:
            self.set_state(fallback_state)
            return

        self._busy = True
        self._refresh_buttons()

        def worker():
            try:
                returned_state = fn()
                next_state = returned_state if isinstance(returned_state, str) else fallback_state
                self.after(0, lambda: self._on_cmd_success(next_state))
            except Exception as exc:
                self.after(0, lambda err=exc: self._on_cmd_error(label, err))

        threading.Thread(target=worker, daemon=True).start()

    def _on_cmd_success(self, next_state: str):
        self._busy = False
        self.set_state(next_state)

    def _on_cmd_error(self, label: str, err: Exception):
        self._busy = False
        self._refresh_buttons()
        messagebox.showerror(f"{label} Error", str(err), parent=self)

    def _handle_procedure_click(self):
        if self._state == "PARKED":
            self._dispatch("Start Procedure", self.on_start_procedure, "OSCILATING")
        elif self._state in ("IDLE", "OSCILATING", "OSC_START"):
            self._dispatch("Stop Procedure", self.on_stop_procedure, "PARKED")

    def _handle_stage_click(self):
        if self._state == "PARKED":
            self._dispatch("Pick Up", self.on_pick_up, "IDLE")
        elif self._state == "IDLE":
            self._dispatch("Park", self.on_park, "PARKED")

    def _handle_osc_click(self):
        if self._state == "IDLE":
            self._dispatch("Start Oscillation", self.on_start_osc, "OSCILATING")
        elif self._state in ("OSCILATING", "OSC_START"):
            self._dispatch("Stop Oscillation", self.on_stop_osc, "IDLE")