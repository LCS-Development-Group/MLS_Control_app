import tkinter as tk
import time
from theme import COLORS, FONTS
from widgets import (
    FloatParamWidget,
    ReadOnlyFloatWidget,
    TravelDiagramWidget,
    EStopWidget,
    ConnectionWidget,
    ControlWidget,
)


class MockMLS:
    def __init__(self):
        self._freq = 2.50
        self._amp = 10.0
        self._center = 12.50
        self._low_margin = 2.0
        self._up_margin = 2.0
        self._screw_pos = 0.0
        self._connected_port: str | None = None
        self._state = "PARKED"

    # --- Connection ---
    def list_ports(self) -> list[str]:
        print("[MOCK] Scanning ports...")
        time.sleep(0.1)
        return ["COM3", "COM4", "/dev/ttyACM0"]

    def connect(self, port: str) -> None:
        print(f"[TX] Connecting to {port}...")
        time.sleep(0.15)
        self._connected_port = port
        print(f"[RX] Connected to {port}")

    def disconnect(self) -> None:
        print(f"[TX] Disconnecting from {self._connected_port}...")
        time.sleep(0.1)
        self._connected_port = None
        print("[RX] Disconnected")

    # --- Motion Control ---
    def start_procedure(self) -> str:
        print("[TX] CMD START_PROCEDURE (0xCAB6)")
        time.sleep(0.15)
        self._state = "OSCILATING"
        return self._state

    def stop_procedure(self) -> str:
        print("[TX] CMD STOP_PROCEDURE (0xCAB7)")
        time.sleep(0.15)
        self._state = "PARKED"
        return self._state

    def pick_up(self) -> str:
        print("[TX] CMD PICK_UP (0xCAB4) -> calibrating & moving to center")
        time.sleep(0.2)
        self._state = "IDLE"
        return self._state

    def park(self) -> str:
        print("[TX] CMD PUT_DOWN (0xCAB5)")
        time.sleep(0.15)
        self._state = "PARKED"
        return self._state

    def start_osc(self) -> str:
        print("[TX] CMD START_OSC (0xCAB2)")
        time.sleep(0.1)
        self._state = "OSCILATING"
        return self._state

    def stop_osc(self) -> str:
        print("[TX] CMD STOP_OSC (0xCAB3)")
        time.sleep(0.1)
        self._state = "IDLE"
        return self._state

    # --- Parameters ---
    def set_frequency(self, freq: float) -> float:
        print(f"[TX] set_frequency({freq})")
        time.sleep(0.15)
        if freq < 0.0 or freq > 100.0:
            raise ValueError(f"Out of bounds (0..100), kept {self._freq}")
        self._freq = freq
        print(f"[RX] confirmed freq={self._freq}")
        return self._freq

    def get_frequency(self) -> float:
        return self._freq

    # --- Emergency Commands ---
    def estop(self) -> None:
        print("[TX] CMD ESTOP (0xCAB0)")
        self._state = "ESTOP"

    def eestop(self) -> None:
        print("[TX] CMD EESTOP (0xCAB1)")
        self._state = "EESTOP"

    def reset(self) -> None:
        print("[TX] CMD RESET (0xCAB8)")
        self._state = "PARKED"


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Mode-Lock Stater")
        self.root.configure(bg=COLORS["bg"])
        self.root.resizable(False, False)

        self._interface = MockMLS()
        self._build_ui()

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

    # --- Row 0 ---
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
            initial_state="PARKED",
        )
        self._control_widget.pack(fill="both", expand=True)

    def _build_estop_container(self, parent, row: int, col: int):
        card = self._make_card_section(parent, "Emergency", row=row, col=col, padx=(14, 0))
        self._estop_widget = EStopWidget(
            card,
            on_estop=self._interface.estop,
            on_eestop=self._interface.eestop,
            on_reset=self._interface.reset,
            on_state_change=lambda st: self._control_widget.set_state(st),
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
            initial_value=self._interface.get_frequency(),
        )
        self._frequency_param_widget.pack(fill="x", pady=(0, 12))

        self._amplitude_param_widget = FloatParamWidget(
            card,
            title="Amplitude",
            unit="mm",
            step=0.5,
            decimals=2,
            on_change=lambda v: self._diagram.update_values(amplitude_pp=v),
            initial_value=10.0,
        )
        self._amplitude_param_widget.pack(fill="x", pady=(0, 12))

        self._center_param_widget = FloatParamWidget(
            card,
            title="Center",
            unit="mm",
            step=0.25,
            decimals=2,
            on_change=lambda v: self._diagram.update_values(center=v),
            initial_value=12.50,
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
            initial_value=0.0,
        )
        self._screw_pos_widget.pack(fill="x", pady=(0, 12))

        self._low_lim_param_widget = FloatParamWidget(
            card,
            title="Lower margin",
            unit="mm",
            step=0.25,
            decimals=2,
            on_change=lambda v: self._diagram.update_values(lower_margin=v),
            initial_value=2.0,
        )
        self._low_lim_param_widget.pack(fill="x", pady=(0, 12))

        self._up_lim_param_widget = FloatParamWidget(
            card,
            title="Upper margin",
            unit="mm",
            step=0.25,
            decimals=2,
            on_change=lambda v: self._diagram.update_values(upper_margin=v),
            initial_value=2.0,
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