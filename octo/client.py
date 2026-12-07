from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

# Build-volume defaults (override in .env)
BED_WIDTH = float(os.getenv("BED_WIDTH", "220"))
BED_DEPTH = float(os.getenv("BED_DEPTH", "220"))
BED_HEIGHT = float(os.getenv("BED_HEIGHT", "250"))
DEFAULT_PORT = os.getenv("PRINTER_PORT", "/dev/ttyUSB0")
DEFAULT_BAUD = int(os.getenv("PRINTER_BAUD", "115200"))


class OctoClient:
    """Thin OctoPrint REST wrapper."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float = 15.0,
    ) -> None:
        self.base_url = (base_url or os.getenv("OCTOPRINT_URL", "")).rstrip("/")
        self.api_key = api_key or os.getenv("OCTOPRINT_API_KEY", "")
        if not self.base_url:
            raise ValueError("OCTOPRINT_URL is missing")
        if not self.api_key:
            raise ValueError("OCTOPRINT_API_KEY is missing")
        self.timeout = timeout
        self.bed_width = BED_WIDTH
        self.bed_depth = BED_DEPTH
        self.bed_height = BED_HEIGHT
        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-Api-Key": self.api_key,
                "Content-Type": "application/json",
            }
        )

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def get(self, path: str, **kwargs: Any) -> Any:
        r = self.session.get(self._url(path), timeout=self.timeout, **kwargs)
        r.raise_for_status()
        if r.content:
            return r.json()
        return None

    def post(self, path: str, payload: dict[str, Any] | None = None, **kwargs: Any) -> Any:
        r = self.session.post(
            self._url(path),
            json=payload or {},
            timeout=self.timeout,
            **kwargs,
        )
        r.raise_for_status()
        if r.content:
            return r.json()
        return None

    # --- status ---

    def version(self) -> dict[str, Any]:
        return self.get("/api/version")

    def connection(self) -> dict[str, Any]:
        return self.get("/api/connection")

    def printer(self) -> dict[str, Any]:
        return self.get("/api/printer")

    def job(self) -> dict[str, Any]:
        return self.get("/api/job")

    def status_summary(self) -> dict[str, Any]:
        conn = self.connection()
        current = conn.get("current", {})
        state = current.get("state") or "Unknown"
        tool: dict[str, Any] = {}
        bed: dict[str, Any] = {}
        job_file = None
        progress = None
        try:
            printer = self.printer()
            state = printer.get("state", {}).get("text") or state
            temps = printer.get("temperature", {})
            tool = temps.get("tool0", {}) or {}
            bed = temps.get("bed", {}) or {}
        except requests.HTTPError:
            # 409 when serial not connected
            pass
        try:
            job = self.job()
            job_file = (job.get("job") or {}).get("file", {}).get("name")
            progress = (job.get("progress") or {}).get("completion")
        except requests.HTTPError:
            pass
        return {
            "octoprint": self.version().get("text"),
            "state": state,
            "port": current.get("port"),
            "baudrate": current.get("baudrate"),
            "profile": current.get("printerProfile"),
            "tool_c": tool.get("actual"),
            "tool_target": tool.get("target"),
            "bed_c": bed.get("actual"),
            "bed_target": bed.get("target"),
            "job_file": job_file,
            "progress": progress,
            "webcam": f"{self.base_url}/webcam/?action=stream",
            "ui": self.base_url,
            "bed": {
                "width": self.bed_width,
                "depth": self.bed_depth,
                "height": self.bed_height,
            },
        }

    # --- connection ---

    def connect_printer(
        self,
        port: str | None = None,
        baudrate: int | None = None,
        printer_profile: str = "_default",
        wait: bool = True,
        timeout_s: float = 30.0,
    ) -> str:
        port = port or DEFAULT_PORT
        baudrate = baudrate if baudrate is not None else DEFAULT_BAUD
        current = self.connection().get("current", {})
        if current.get("state") == "Operational":
            return "Operational"
        self.post(
            "/api/connection",
            {
                "command": "connect",
                "port": port,
                "baudrate": baudrate,
                "printerProfile": printer_profile,
                "save": True,
            },
        )
        if not wait:
            return self.connection().get("current", {}).get("state") or "Connecting"
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            state = self.connection().get("current", {}).get("state")
            if state == "Operational":
                return state
            if state in {"Error", "Offline after error", "Closed with error"}:
                raise RuntimeError(f"Printer connection failed: {state}")
            time.sleep(1.0)
        raise TimeoutError("Printer did not become Operational in time")

    def disconnect_printer(self) -> None:
        self.post("/api/connection", {"command": "disconnect"})

    def ensure_ready(self) -> str:
        """Connect if needed and return Operational state."""
        return self.connect_printer(wait=True)

    # --- control / gcode ---

    def send_commands(self, *commands: str) -> None:
        if len(commands) == 1:
            self.post("/api/printer/command", {"command": commands[0]})
        else:
            self.post("/api/printer/command", {"commands": list(commands)})

    def home(self, axes: list[str] | None = None) -> None:
        self.post(
            "/api/printer/printhead",
            {"command": "home", "axes": axes or ["x", "y", "z"]},
        )

    def jog(
        self,
        x: float | None = None,
        y: float | None = None,
        z: float | None = None,
        speed: int | None = None,
        absolute: bool = False,
    ) -> None:
        payload: dict[str, Any] = {"command": "jog", "absolute": absolute}
        if x is not None:
            payload["x"] = x
        if y is not None:
            payload["y"] = y
        if z is not None:
            payload["z"] = z
        if speed is not None:
            payload["speed"] = speed
        self.post("/api/printer/printhead", payload)

    def get_position(self) -> None:
        """Ask firmware for position (reply appears in OctoPrint terminal)."""
        self.send_commands("M114")

    # --- fast macros ---

    def heaters_off(self) -> None:
        self.send_commands("M104 S0", "M140 S0")

    def fans_off(self) -> None:
        self.send_commands("M107")

    def cool_down(self) -> None:
        """Heaters + part fan off."""
        self.send_commands("M104 S0", "M140 S0", "M107")

    def set_tool_temp(self, celsius: float) -> None:
        self.send_commands(f"M104 S{celsius:g}")

    def set_bed_temp(self, celsius: float) -> None:
        self.send_commands(f"M140 S{celsius:g}")

    def center_xy(self, speed: int = 3000) -> None:
        self.jog(
            x=self.bed_width / 2,
            y=self.bed_depth / 2,
            absolute=True,
            speed=speed,
        )

    def z_max(self, speed: int = 900) -> None:
        self.jog(z=self.bed_height, absolute=True, speed=speed)

    def park(self, speed_xy: int = 3000, speed_z: int = 900) -> None:
        """Raise Z, then move to bed center — safe idle pose."""
        self.z_max(speed=speed_z)
        self.center_xy(speed=speed_xy)

    # --- files / jobs ---

    def list_files(self, recursive: bool = True) -> list[dict[str, Any]]:
        data = self.get("/api/files", params={"recursive": str(recursive).lower()})
        return data.get("files", []) if data else []

    def upload_gcode(
        self,
        path: str | Path,
        select: bool = False,
        print_after: bool = False,
        location: str = "local",
    ) -> dict[str, Any]:
        path = Path(path)
        with path.open("rb") as fh:
            r = requests.post(
                self._url(f"/api/files/{location}"),
                headers={"X-Api-Key": self.api_key},
                files={"file": (path.name, fh, "application/octet-stream")},
                data={
                    "select": str(select).lower(),
                    "print": str(print_after).lower(),
                },
                timeout=self.timeout,
            )
        r.raise_for_status()
        return r.json()

    def start_print(self) -> None:
        self.post("/api/job", {"command": "start"})

    def cancel_print(self) -> None:
        self.post("/api/job", {"command": "cancel"})

    def pause_print(self) -> None:
        self.post("/api/job", {"command": "pause", "action": "pause"})

    def resume_print(self) -> None:
        self.post("/api/job", {"command": "pause", "action": "resume"})
