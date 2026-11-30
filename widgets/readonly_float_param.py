import tkinter as tk
from tkinter import messagebox
import threading
from typing import Callable
from theme import COLORS, FONTS


class ReadOnlyFloatWidget(tk.Frame):
    def __init__(
        self,
        parent,
        title: str,
        unit: str = "",
        decimals: int = 2,
        getter: Callable[[], float] | None = None,
        on_change: Callable[[float], None] | None = None,
        initial_value: float = 0.0,
    ):
        super().__init__(parent, bg=COLORS["card"])

        self.title = title
        self.unit = unit
        self.decimals = decimals
        self.getter = getter
        self.on_change = on_change
        self._busy = False

        self.columnconfigure(0, weight=1)

        title_text = f"{title} [{unit}]" if unit else title
        tk.Label(
            self, text=title_text, font=FONTS["label"],
            bg=COLORS["card"], fg=COLORS["text"], anchor="w"
        ).grid(row=0, column=0, sticky="ew", pady=(0, 6))

        self.val_var = tk.StringVar(value=self._fmt(initial_value))
        self.lbl_value = tk.Label(
            self, textvariable=self.val_var, font=FONTS["input"],
            bg=COLORS["surface"], fg=COLORS["text"], anchor="center",
            highlightbackground=COLORS["card_border"], highlightthickness=1,
        )
        self.lbl_value.grid(row=1, column=0, sticky="ew", ipady=4)

    def _fmt(self, val: float) -> str:
        return f"{val:.{self.decimals}f}"

    def set_value(self, val: float):
        self.val_var.set(self._fmt(val))
        if self.on_change is not None:
            self.on_change(val)

    def sync_from_device(self):
        if self.getter is None or self._busy:
            return

        self._busy = True

        def worker():
            try:
                val = self.getter()
                self.after(0, lambda: self._on_sync_success(val))
            except Exception as exc:
                self.after(0, lambda err=exc: self._on_sync_error(err))

        threading.Thread(target=worker, daemon=True).start()

    def _on_sync_success(self, val: float):
        self._busy = False
        self.set_value(val)

    def _on_sync_error(self, err: Exception):
        self._busy = False
        messagebox.showerror(f"{self.title} Error", str(err), parent=self)