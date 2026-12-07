from __future__ import annotations

import json
import sys
import webbrowser

import click

from .client import OctoClient


def _client() -> OctoClient:
    try:
        return OctoClient()
    except ValueError as exc:
        click.echo(f"Config error: {exc}", err=True)
        sys.exit(1)


def _ok(msg: str) -> None:
    click.echo(msg)


@click.group()
def main() -> None:
    """Control a 3D printer through OctoPrint."""


# ---------- status / links ----------


@main.command()
def status() -> None:
    """Show printer + OctoPrint status."""
    c = _client()
    try:
        s = c.status_summary()
    except Exception as exc:  # noqa: BLE001
        click.echo(f"Failed to reach OctoPrint: {exc}", err=True)
        sys.exit(1)

    click.echo(f"OctoPrint : {s['octoprint']}")
    click.echo(f"State     : {s['state']}")
    click.echo(f"Port      : {s['port']} @ {s['baudrate']}")
    click.echo(f"Profile   : {s['profile']}")
    click.echo(f"Nozzle    : {s['tool_c']}°C (target {s['tool_target']}°C)")
    click.echo(f"Bed       : {s['bed_c']}°C (target {s['bed_target']}°C)")
    click.echo(f"Job       : {s['job_file'] or '(idle)'}")
    if s["progress"] is not None:
        click.echo(f"Progress  : {s['progress']:.1f}%")
    bed = s["bed"]
    click.echo(f"Volume    : {bed['width']:g} x {bed['depth']:g} x {bed['height']:g} mm")
    click.echo(f"UI        : {s['ui']}")
    click.echo(f"Webcam    : {s['webcam']}")


@main.command("json-status")
def json_status() -> None:
    """Machine-readable status dump."""
    click.echo(json.dumps(_client().status_summary(), indent=2))


@main.command()
@click.option("--cam", is_flag=True, help="Open webcam stream instead of OctoPrint UI")
def open(cam: bool) -> None:
    """Open OctoPrint UI (or webcam) in the browser."""
    c = _client()
    url = c.status_summary()["webcam"] if cam else c.base_url
    webbrowser.open(url)
    _ok(url)


# ---------- connection ----------


@main.command("connect")
@click.option("--port", default=None, help="Serial port (default from .env)")
@click.option("--baud", default=None, type=int, help="Baud rate")
@click.option("--no-wait", is_flag=True, help="Do not wait until Operational")
def connect_cmd(port: str | None, baud: int | None, no_wait: bool) -> None:
    """Connect OctoPrint to the printer serial port."""
    state = _client().connect_printer(port=port, baudrate=baud, wait=not no_wait)
    _ok(f"Connected — state: {state}")


@main.command()
def disconnect() -> None:
    """Disconnect the printer."""
    _client().disconnect_printer()
    _ok("Disconnect requested")


@main.command()
def ready() -> None:
    """Connect if needed, then show status. One command to get going."""
    c = _client()
    try:
        state = c.ensure_ready()
        _ok(f"Ready ({state})")
    except Exception as exc:  # noqa: BLE001
        click.echo(f"Not ready: {exc}", err=True)
        sys.exit(1)
    ctx = click.get_current_context()
    ctx.invoke(status)


# ---------- motion ----------


@main.command()
@click.option("--axes", default="xyz", help="Axes to home, e.g. xy or xyz")
def home(axes: str) -> None:
    """Home selected axes."""
    axis_list = [a for a in axes.lower() if a in "xyz"]
    if not axis_list:
        raise click.UsageError("Use axes like xy or xyz")
    _client().home(axis_list)
    _ok(f"Homing: {', '.join(axis_list)}")


@main.command()
@click.option("-x", type=float, default=None)
@click.option("-y", type=float, default=None)
@click.option("-z", type=float, default=None)
@click.option("--speed", type=int, default=None, help="mm/min")
@click.option("--absolute", is_flag=True, help="Treat coords as absolute")
def jog(x: float | None, y: float | None, z: float | None, speed: int | None, absolute: bool) -> None:
    """Jog the print head (relative by default)."""
    if x is None and y is None and z is None:
        raise click.UsageError("Provide at least one of -x/-y/-z")
    _client().jog(x=x, y=y, z=z, speed=speed, absolute=absolute)
    parts = []
    if x is not None:
        parts.append(f"X{x}")
    if y is not None:
        parts.append(f"Y{y}")
    if z is not None:
        parts.append(f"Z{z}")
    _ok(f"Jog {' '.join(parts)}" + (" (absolute)" if absolute else ""))


@main.command()
def center() -> None:
    """Move to bed center (X/Y)."""
    c = _client()
    c.center_xy()
    _ok(f"Centered at X{c.bed_width/2:g} Y{c.bed_depth/2:g}")


@main.command("zmax")
def zmax() -> None:
    """Raise Z to max height."""
    c = _client()
    c.z_max()
    _ok(f"Z → {c.bed_height:g}")


@main.command()
def park() -> None:
    """Raise Z to max, then center XY (safe idle pose)."""
    _client().park()
    _ok("Parked (Z max + center)")


@main.command("gcode")
@click.argument("commands", nargs=-1, required=True)
def gcode_cmd(commands: tuple[str, ...]) -> None:
    """Send one or more raw G-code commands."""
    _client().send_commands(*commands)
    for cmd in commands:
        click.echo(f"> {cmd}")


# ---------- temperature / fans ----------


@main.command()
def cool() -> None:
    """Turn off nozzle, bed, and part-cooling fan."""
    _client().cool_down()
    _ok("Heaters + fan off")


@main.command("heaters-off")
def heaters_off() -> None:
    """Turn off nozzle and bed heaters only."""
    _client().heaters_off()
    _ok("Heaters off")


@main.command("fans-off")
def fans_off() -> None:
    """Turn off part-cooling fan."""
    _client().fans_off()
    _ok("Fan off")


@main.command()
@click.option("--tool", type=float, default=None, help="Nozzle target °C")
@click.option("--bed", type=float, default=None, help="Bed target °C")
def heat(tool: float | None, bed: float | None) -> None:
    """Set temperatures (does not wait)."""
    if tool is None and bed is None:
        raise click.UsageError("Provide --tool and/or --bed")
    c = _client()
    if tool is not None:
        c.set_tool_temp(tool)
        click.echo(f"Nozzle → {tool:g}°C")
    if bed is not None:
        c.set_bed_temp(bed)
        click.echo(f"Bed → {bed:g}°C")


# ---------- files / jobs ----------


@main.command("files")
def files_cmd() -> None:
    """List files on OctoPrint."""
    files = _client().list_files()
    for f in files:
        size = f.get("size")
        size_s = f"{size/1024:.0f}K" if isinstance(size, int) else "?"
        click.echo(f"{f.get('type','?'):12} {size_s:>8}  {f.get('name')}")


@main.command("upload")
@click.argument("path", type=click.Path(exists=True, dir_okay=False))
@click.option("--select", is_flag=True, help="Select after upload")
@click.option("--print", "do_print", is_flag=True, help="Start printing after upload")
def upload_cmd(path: str, select: bool, do_print: bool) -> None:
    """Upload a G-code file to OctoPrint."""
    result = _client().upload_gcode(path, select=select or do_print, print_after=do_print)
    name = (result.get("files") or {}).get("local", {}).get("name") or path
    _ok(f"Uploaded: {name}")


@main.command("start")
def start_cmd() -> None:
    """Start the selected print job."""
    _client().start_print()
    _ok("Print started")


@main.command("pause")
def pause_cmd() -> None:
    """Pause the current print."""
    _client().pause_print()
    _ok("Paused")


@main.command("resume")
def resume_cmd() -> None:
    """Resume a paused print."""
    _client().resume_print()
    _ok("Resumed")


@main.command("cancel")
def cancel_cmd() -> None:
    """Cancel the current print."""
    _client().cancel_print()
    _ok("Print cancelled")


if __name__ == "__main__":
    main()
