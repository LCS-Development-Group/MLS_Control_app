import tkinter as tk
from tkinter import messagebox
import threading
from typing import Callable
from theme import COLORS, FONTS


class FloatParamWidget(tk.Frame):
    def __init__(
        self,
        parent,
        title: str,
        unit: str = "",
        step: float = 0.1,
        decimals: int = 3,
        debounce_ms: int = 2000,
        setter: Callable[[float], float] | None = None,
        getter: Callable[[], float] | None = None,
        on_change: Callable[[float], None] | None = None,
        initial_value: float = 0.0,
    ):
        super().__init__(parent, bg=COLORS["card"])

        self.title = title
        self.unit = unit
        self.step = step
        self.decimals = decimals
        self.debounce_ms = debounce_ms
        self.setter = setter
        self.getter = getter
        self.on_change = on_change

        self._confirmed_val: float = initial_value
        self._debounce_id: str | None = None
        self._busy = False

        self.columnconfigure(1, weight=1)

        title_text = f"{title} [{unit}]" if unit else title
        tk.Label(
            self, text=title_text, font=FONTS["label"],
            bg=COLORS["card"], fg=COLORS["text"], anchor="w"
        ).grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 6))

        self.btn_dec = tk.Button(
            self, text="-", width=3, font=FONTS["btn"],
            bg=COLORS["surface"], fg=COLORS["text"],
            activebackground=COLORS["surface_hover"], activeforeground=COLORS["text"],
            relief="flat", bd=0, highlightthickness=0,
            command=lambda: self._nudge(-self.step),
        )
        self.btn_dec.grid(row=1, column=0, sticky="ns", padx=(0, 4))

        self.entry_var = tk.StringVar(value=self._fmt(initial_value))
        self.entry = tk.Entry(
            self, textvariable=self.entry_var, font=FONTS["input"], width=12,
            bg=COLORS["surface"], fg=COLORS["text"], insertbackground=COLORS["text"],
            relief="flat", bd=0, justify="center",
            highlightbackground=COLORS["card_border"], highlightthickness=1,
        )
        self.entry.grid(row=1, column=1, sticky="ew", ipady=4)

        self.btn_inc = tk.Button(
            self, text="+", width=3, font=FONTS["btn"],
            bg=COLORS["surface"], fg=COLORS["text"],
            activebackground=COLORS["surface_hover"], activeforeground=COLORS["text"],
            relief="flat", bd=0, highlightthickness=0,
            command=lambda: self._nudge(self.step),
        )
        self.btn_inc.grid(row=1, column=2, sticky="ns", padx=(4, 0))

        self.lbl_confirmed = tk.Label(
            self, text=self._fmt_confirmed(initial_value), font=FONTS["small"],
            bg=COLORS["card"], fg=COLORS["text_muted"], anchor="w",
        )
        self.lbl_confirmed.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(4, 0))

        self.entry.bind("<KeyRelease>", self._on_key_release)
        self.entry.bind("<Return>", self._on_commit_now)

    def _fmt(self, val: float) -> str:
        return f"{val:.{self.decimals}f}"

    def _fmt_confirmed(self, val: float) -> str:
        suffix = f" {self.unit}" if self.unit else ""
        return f"Device: {self._fmt(val)}{suffix}"

    def _parse_entry(self) -> float | None:
        try:
            return float(self.entry_var.get().strip())
        except ValueError:
            return None

    def _nudge(self, delta: float):
        val = self._parse_entry()
        if val is None:
            val = self._confirmed_val
        new_val = round(val + delta, self.decimals)
        self.entry_var.set(self._fmt(new_val))
        self._mark_dirty()

    def _on_key_release(self, event):
        if event.keysym in ("Return", "Tab", "Shift_L", "Shift_R", "Control_L", "Control_R", "Left", "Right"):
            return
        self._mark_dirty()

    def _on_commit_now(self, _event=None):
        self._cancel_debounce()
        self._dispatch_set()

    def _mark_dirty(self):
        self.entry.configure(fg=COLORS["text_dirty"])
        self._cancel_debounce()
        self._debounce_id = self.after(self.debounce_ms, self._dispatch_set)

    def _cancel_debounce(self):
        if self._debounce_id is not None:
            self.after_cancel(self._debounce_id)
            self._debounce_id = None

    def _dispatch_set(self):
        self._debounce_id = None
        val = self._parse_entry()
        if val is None:
            messagebox.showerror(f"{self.title} Error", f"Invalid number: '{self.entry_var.get()}'", parent=self)
            self.entry_var.set(self._fmt(self._confirmed_val))
            self.entry.configure(fg=COLORS["text"])
            return

        if self.setter is None:
            self._on_set_success(val)
            return

        if self._busy:
            return

        self._busy = True

        def worker():
            try:
                confirmed = self.setter(val)
                self.after(0, lambda: self._on_set_success(confirmed))
            except Exception as exc:
                self.after(0, lambda err=exc: self._on_set_error(err))

        threading.Thread(target=worker, daemon=True).start()

    def _on_set_success(self, confirmed_val: float):
        self._busy = False
        self._confirmed_val = confirmed_val
        self.lbl_confirmed.configure(text=self._fmt_confirmed(confirmed_val))
        self.entry_var.set(self._fmt(confirmed_val))
        self.entry.configure(fg=COLORS["text"])
        if self.on_change is not None:
            self.on_change(confirmed_val)

    def _on_set_error(self, err: Exception):
        self._busy = False
        messagebox.showerror(f"{self.title} Error", str(err), parent=self)
        self.entry_var.set(self._fmt(self._confirmed_val))
        self.entry.configure(fg=COLORS["text"])

    def sync_from_device(self):
        if self.getter is None or self._busy:
            return

        def worker():
            try:
                val = self.getter()
                self.after(0, lambda: self._on_set_success(val))
            except Exception as exc:
                self.after(0, lambda err=exc: self._on_set_error(err))

        threading.Thread(target=worker, daemon=True).start()