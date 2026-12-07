# NozzleLink

Control a 3D printer through [OctoPrint](https://octoprint.org/).  
One script, **`./ender`**, talks to the printer over the network so you, a script, or an agent can check status, move the head, set temperatures, and upload G-code.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env   # set OCTOPRINT_URL and OCTOPRINT_API_KEY
chmod +x ender         # once
./ender ready          # connect + status
```

First run of `./ender` creates `.venv` and installs the package if needed.  
`.env` stays on your machine. It is gitignored.

## Commands

| Goal | Command |
|------|---------|
| Status | `./ender status` |
| Connect + status | `./ender ready` |
| Home all axes | `./ender home` |
| Bed center | `./ender center` |
| Z to max | `./ender zmax` |
| Safe park | `./ender park` |
| Cool down | `./ender cool` |
| Relative move | `./ender jog -x 10 -y -5` |
| Absolute move | `./ender jog -z 250 --absolute` |
| Raw G-code | `./ender gcode "M114"` |
| Heat | `./ender heat --tool 200 --bed 60` |
| List files | `./ender files` |
| Upload | `./ender upload file.gcode --select` |
| Open UI | `./ender open` |
| Open cam | `./ender open --cam` |
| JSON status | `./ender json-status` |

Same shortcuts via Make: `make status`, `make park`, `make cool`.

Full list: `./ender --help`  
Cheatsheet: [docs/CHEATSHEET.md](docs/CHEATSHEET.md)

From Python:

```python
from octo import OctoClient

printer = OctoClient()  # reads OCTOPRINT_URL and OCTOPRINT_API_KEY
print(printer.status_summary())
```

## Layout

```
ender                 launcher
Makefile              make status / make park / …
.env.example          config template
octo/                 Python client + CLI
docs/                 cheatsheet and hardware notes
```

## Docs

| Doc | What’s in it |
|-----|----------------|
| [docs/CHEATSHEET.md](docs/CHEATSHEET.md) | Copy-paste commands |
| [docs/HARDWARE.md](docs/HARDWARE.md) | What to record for your printer |
| [UPGRADE.md](UPGRADE.md) | Why an old OctoPi image should be reflashed |

## Safety

- Keep the bed clear before home, jog, or park.
- After `cool`, wait. The hotend stays hot.
- Do not leave the first moves unattended.
