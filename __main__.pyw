import tkinter as tk
from theme import COLORS, FONTS
from widgets import (
    FloatParamWidget,
    ReadOnlyFloatWidget,
    TravelDiagramWidget,
    EStopWidget,
    ConnectionWidget,
    ControlWidget,
)

from mls import MLS_interface
UNKNOWN_FLOAT=float("nan")
UNKNOWN_STATE="N/A"

class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Mode-Lock Stater")
        self.root.configure(bg=COLORS["bg"])
        self.root.resizable(False, False)

        self._interface = MLS_interface(timeout=1.0)
        self._build_ui()
        self._bind_unpromted_callbacks()

    def _make_card_section(
        self, parent, title: str, row: int, col: int, padx=(0, 0), pady=(0, 0)
    ) -> tk.Frame:
        wrapper = tk.Frame(parent, bg=COLORS["bg"])
        wrapper.grid(row=row, column=col, padx=padx, pady=pady, sticky="nsew")

        tk.Label(
            wrapper, text=title, font=FONTS["heading"],
            bg=COLORS["bg"], fg=COLORS["text"], anchor="w"
        ).pack(fill="x", pady=(0, 8))

        card = tk.Frame(
            wrapper,
            bg=COLORS["card"],
            padx=14,
            pady=12,
            highlightbackground=COLORS["card_border"],
            highlightthickness=1,
        )
        card.pack(fill="both", expand=True)
        return card

    def _reset_to_unknown(self):
        self._control_widget.set_state(UNKNOWN_STATE)
        self._estop_widget.set_reset_enabled(False)
        for widget in (
            self._frequency_param_widget,
            self._amplitude_param_widget,
            self._center_param_widget,
            self._low_lim_param_widget,
            self._up_lim_param_widget,
            self._screw_pos_widget,
        ):
            widget.set_value(UNKNOWN_FLOAT)

    def _bind_unpromted_callbacks(self):
        self._interface.register_unprompted_status_cb(
            lambda st: self.root.after(0, lambda: self._handle_status_update(st))
        )
        self._interface.register_unprompted_screw_cb(
            lambda pos: self.root.after(0, lambda: self._screw_pos_widget.set_value(pos))
        )

    def _build_connection_container(self, parent, row: int, col: int):
        card = self._make_card_section(parent, "Connection", row=row, col=col, padx=(0, 14))
        self._connection_widget = ConnectionWidget(
            card,
            get_ports=self._interface.list_ports,
            on_connect=self._interface.connect,
            on_disconnect=self._interface.disconnect,
        )
        self._connection_widget.pack(fill="both", expand=True)

    def _build_control_container(self, parent, row: int, col: int):
        card = self._make_card_section(parent, "Control", row=row, col=col)
        self._control_widget = ControlWidget(
            card,
            on_start_procedure=self._interface.start_procedure,
            on_stop_procedure=self._interface.stop_procedure,
            on_pick_up=self._interface.pick_up,
            on_park=self._interface.park,
            on_start_osc=self._interface.start_osc,
            on_stop_osc=self._interface.stop_osc,
            initial_state=UNKNOWN_STATE,
        )
        self._control_widget.pack(fill="both", expand=True)

    def _build_estop_container(self, parent, row: int, col: int):
        card = self._make_card_section(parent, "Emergency", row=row, col=col, padx=(14, 0))
        self._estop_widget = EStopWidget(
            card,
            on_estop=self._interface.estop,
            on_eestop=self._interface.eestop,
            on_reset=self._interface.reset,
        )
        self._estop_widget.pack(fill="both", expand=True)

    # --- Row 1 ---
    def _build_parameter_container(self, parent, row: int, col: int):
        card = self._make_card_section(
            parent, "Parameters", row=row, col=col, padx=(0, 14), pady=(14, 0)
        )

        self._frequency_param_widget = FloatParamWidget(
            card,
            title="Frequency",
            unit="Hz",
            step=0.25,
            decimals=2,
            setter=self._interface.set_frequency,
            getter=self._interface.get_frequency,
            initial_value=UNKNOWN_FLOAT,
        )
        self._frequency_param_widget.pack(fill="x", pady=(0, 12))

        self._amplitude_param_widget = FloatParamWidget(
            card,
            title="Amplitude",
            unit="mm",
            step=0.5,
            decimals=2,
            on_change=lambda v: self._diagram.update_values(amplitude_pp=v),
            initial_value=UNKNOWN_FLOAT,
        )
        self._amplitude_param_widget.pack(fill="x", pady=(0, 12))

        self._center_param_widget = FloatParamWidget(
            card,
            title="Center",
            unit="mm",
            step=0.25,
            decimals=2,
            on_change=lambda v: self._diagram.update_values(center=v),
            initial_value=UNKNOWN_FLOAT,
        )
        self._center_param_widget.pack(fill="x")

    def _build_diagram_container(self, parent, row: int, col: int):
        card = self._make_card_section(
            parent, "Stage Travel [mm]", row=row, col=col, pady=(14, 0)
        )
        self._diagram = TravelDiagramWidget(
            card,
            max_travel=25.0,
            lower_margin=2.0,
            upper_margin=2.0,
            screw_pos=0.0,
            center=12.50,
            amplitude_pp=10.0,
            profile="linear",
        )
        self._diagram.pack(fill="both", expand=True)

    def _build_limits_container(self, parent, row: int, col: int):
        card = self._make_card_section(
            parent, "Limits", row=row, col=col, padx=(14, 0), pady=(14, 0)
        )

        self._screw_pos_widget = ReadOnlyFloatWidget(
            card,
            title="μm Screw pos",
            unit="mm",
            decimals=2,
            getter=None,
            on_change=lambda v: self._diagram.update_values(screw_pos=v),
            initial_value=UNKNOWN_FLOAT,
        )
        self._screw_pos_widget.pack(fill="x", pady=(0, 12))

        self._low_lim_param_widget = FloatParamWidget(
            card,
            title="Lower margin",
            unit="mm",
            step=0.25,
            decimals=2,
            on_change=lambda v: self._diagram.update_values(lower_margin=v),
            initial_value=UNKNOWN_FLOAT,
        )
        self._low_lim_param_widget.pack(fill="x", pady=(0, 12))

        self._up_lim_param_widget = FloatParamWidget(
            card,
            title="Upper margin",
            unit="mm",
            step=0.25,
            decimals=2,
            on_change=lambda v: self._diagram.update_values(upper_margin=v),
            initial_value=UNKNOWN_FLOAT,
        )
        self._up_lim_param_widget.pack(fill="x")

    def _build_ui(self):
        main_frame = tk.Frame(self.root, bg=COLORS["bg"], padx=14, pady=14)
        main_frame.pack(fill="both", expand=True)

        main_frame.columnconfigure(0, weight=0)
        main_frame.columnconfigure(1, weight=1)
        main_frame.columnconfigure(2, weight=0)

        self._build_connection_container(main_frame, row=0, col=0)
        self._build_control_container(main_frame, row=0, col=1)
        self._build_estop_container(main_frame, row=0, col=2)

        self._build_parameter_container(main_frame, row=1, col=0)
        self._build_diagram_container(main_frame, row=1, col=1)
        self._build_limits_container(main_frame, row=1, col=2)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    App().run()