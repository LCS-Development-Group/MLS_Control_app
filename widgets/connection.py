import tkinter as tk
from tkinter import ttk, messagebox
import threading
from typing import Callable
from theme import COLORS, FONTS
from .tooltip import Tooltip


class ConnectionWidget(tk.Frame):
    def __init__(
        self,
        parent,
        get_ports: Callable[[], list[str]] | None = None,
        on_connect: Callable[[str], None] | None = None,
        on_disconnect: Callable[[], None] | None = None,
        on_connection_change: Callable[[bool], None] | None = None,
    ):
        super().__init__(parent, bg=COLORS["card"])

        self.get_ports = get_ports
        self.on_connect = on_connect
        self.on_disconnect = on_disconnect
        self.on_connection_change = on_connection_change

        self._connected = False
        self._busy = False

        self._configure_combobox_style()

        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=0)

        # Row 0: Label
        tk.Label(
            self,
            text="Serial Port",
            font=FONTS["label"],
            bg=COLORS["card"],
            fg=COLORS["text"],
            anchor="w",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))

        # Row 1: Port dropdown + Refresh button
        self.port_var = tk.StringVar()
        self.cmb_ports = ttk.Combobox(
            self,
            textvariable=self.port_var,
            state="readonly",
            font=FONTS["input"],
            width=12,
            style="Dark.TCombobox",
        )
        self.cmb_ports.grid(row=1, column=0, sticky="ew", padx=(0, 4), ipady=3)

        self.btn_refresh = tk.Button(
            self,
            text="↻",
            width=3,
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
            command=self.refresh_ports,
        )
        self.btn_refresh.grid(row=1, column=1, sticky="ns")
        Tooltip(self.btn_refresh, "Refresh available ports")

        # Row 2: Connect / Disconnect button
        self.btn_connect = tk.Button(
            self,
            text="Connect",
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
            command=self._toggle_connection,
        )
        self.btn_connect.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 8), ipady=4)

        # Row 3: Connection status readout
        status_row = tk.Frame(self, bg=COLORS["card"])
        status_row.grid(row=3, column=0, columnspan=2, sticky="ew")

        self.lbl_dot = tk.Label(
            status_row,
            text="●",
            font=FONTS["small"],
            bg=COLORS["card"],
            fg=COLORS["text_muted"],
        )
        self.lbl_dot.pack(side="left", padx=(0, 5))

        self.lbl_status = tk.Label(
            status_row,
            text="Disconnected",
            font=FONTS["small"],
            bg=COLORS["card"],
            fg=COLORS["text_muted"],
            anchor="w",
        )
        self.lbl_status.pack(side="left", fill="x", expand=True)

        self.refresh_ports()

    def _configure_combobox_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Dark.TCombobox",
            fieldbackground=COLORS["surface"],
            background=COLORS["surface"],
            foreground=COLORS["text"],
            arrowcolor=COLORS["text"],
            bordercolor=COLORS["card_border"],
            lightcolor=COLORS["card_border"],
            darkcolor=COLORS["card_border"],
            selectbackground=COLORS["surface_hover"],
            selectforeground=COLORS["text"],
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", COLORS["surface"]), ("disabled", "#151515")],
            foreground=[("readonly", COLORS["text"]), ("disabled", "#555555")],
        )
        self.option_add("*TCombobox*Listbox.background", COLORS["surface"])
        self.option_add("*TCombobox*Listbox.foreground", COLORS["text"])
        self.option_add("*TCombobox*Listbox.selectBackground", COLORS["surface_hover"])
        self.option_add("*TCombobox*Listbox.selectForeground", COLORS["text"])

    @property
    def is_connected(self) -> bool:
        return self._connected

    def refresh_ports(self):
        if self._connected or self._busy:
            return
        if self.get_ports is None:
            return

        self._busy = True
        self.btn_refresh.configure(state="disabled")

        def worker():
            try:
                ports = self.get_ports() or []
                self.after(0, lambda: self._on_ports_loaded(ports))
            except Exception as exc:
                self.after(0, lambda err=exc: self._on_ports_error(err))

        threading.Thread(target=worker, daemon=True).start()

    def _on_ports_loaded(self, ports: list[str]):
        self._busy = False
        if not self._connected:
            self.btn_refresh.configure(state="normal")

        current = self.port_var.get()
        self.cmb_ports["values"] = ports
        if current in ports:
            self.port_var.set(current)
        elif ports:
            self.port_var.set(ports[0])
        else:
            self.port_var.set("")

    def _on_ports_error(self, err: Exception):
        self._busy = False
        if not self._connected:
            self.btn_refresh.configure(state="normal")
        messagebox.showerror("Port Scan Error", str(err), parent=self)

    def _toggle_connection(self):
        if self._busy:
            return
        if self._connected:
            self._disconnect()
        else:
            self._connect()

    def _connect(self):
        port = self.port_var.get().strip()
        if not port:
            messagebox.showwarning("No Port Selected", "Select a port first.", parent=self)
            return

        if self.on_connect is None:
            self._set_connected_state(True, port)
            return

        self._busy = True
        self.btn_connect.configure(state="disabled", text="Connecting...")
        self.cmb_ports.configure(state="disabled")
        self.btn_refresh.configure(state="disabled")

        def worker():
            try:
                self.on_connect(port)
                self.after(0, lambda: self._set_connected_state(True, port))
            except Exception as exc:
                self.after(0, lambda err=exc: self._on_connect_error(err))

        threading.Thread(target=worker, daemon=True).start()

    def _disconnect(self):
        if self.on_disconnect is None:
            self._set_connected_state(False, "")
            return

        self._busy = True
        self.btn_connect.configure(state="disabled", text="Disconnecting...")

        def worker():
            try:
                self.on_disconnect()
                self.after(0, lambda: self._set_connected_state(False, ""))
            except Exception as exc:
                self.after(0, lambda err=exc: self._on_disconnect_error(err))

        threading.Thread(target=worker, daemon=True).start()

    def _set_connected_state(self, connected: bool, port: str):
        self._busy = False
        self._connected = connected

        if connected:
            self.cmb_ports.configure(state="disabled")
            self.btn_refresh.configure(state="disabled")
            self.btn_connect.configure(
                state="normal",
                text="Disconnect",
                bg="#2B3A2E",
                highlightbackground="#4CAF50",
            )
            self.lbl_dot.configure(fg="#4CAF50")
            self.lbl_status.configure(text=f"Connected ({port})", fg=COLORS["text"])
        else:
            self.cmb_ports.configure(state="readonly")
            self.btn_refresh.configure(state="normal")
            self.btn_connect.configure(
                state="normal",
                text="Connect",
                bg=COLORS["surface"],
                highlightbackground=COLORS["card_border"],
            )
            self.lbl_dot.configure(fg=COLORS["text_muted"])
            self.lbl_status.configure(text="Disconnected", fg=COLORS["text_muted"])

        if self.on_connection_change is not None:
            self.on_connection_change(connected)

    def _on_connect_error(self, err: Exception):
        self._busy = False
        self.cmb_ports.configure(state="readonly")
        self.btn_refresh.configure(state="normal")
        self.btn_connect.configure(state="normal", text="Connect")
        messagebox.showerror("Connection Error", str(err), parent=self)

    def _on_disconnect_error(self, err: Exception):
        self._busy = False
        self.btn_connect.configure(state="normal", text="Disconnect")
        messagebox.showerror("Disconnect Error", str(err), parent=self)