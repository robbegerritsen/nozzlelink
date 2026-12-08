# OctoPi upgrade plan

Related: [README.md](README.md) · [docs/HARDWARE.md](docs/HARDWARE.md) · [docs/CHEATSHEET.md](docs/CHEATSHEET.md)

## Why not in-place update

Current box:

- OctoPi **0.15.1** (2018)
- Raspbian **Stretch** (EOL — `apt` repos 404)
- OctoPrint **1.4.0** on **Python 2.7**
- Hardware: Raspberry Pi 3 Model B

OctoPrint’s updater offers **2.0.2**, but that needs a modern Python/OS. Installing it here would break OctoPrint.

## Backup already saved

Local folder: `backup/octopi-2026-12-07/`

- `octoprint-backup.tgz` — config, users, uploads, profiles (~23 MB)
- `system-info.txt` — OS / OctoPrint versions

## Recommended: fresh OctoPi flash (other PC)

1. Download [Raspberry Pi Imager](https://www.raspberrypi.com/software/)
2. Device → **Raspberry Pi 3**
3. OS → **Other specific-purpose OS** → **3D printing** → **OctoPi**
   - Prefer **Stable OctoPi with New Camera Stack** (CSI camera)
   - Or **stable** (OctoPi 1.1 + OctoPrint 2.x)
4. **Before Write → gear icon:**
   - enable **SSH**
   - set username + strong password
   - Wi‑Fi if needed
   - hostname `octopi`
5. Write → boot Pi on your LAN (keep old SD as rollback)
6. Open `http://octopi.local` (or new IP) → create OctoPrint admin → copy API key
7. Update this repo `.env`: `OCTOPRINT_URL`, `OCTOPRINT_API_KEY`, `PI_HOST`, `PI_USER`, `PI_PASS`
8. Give Cursor SSH access:

```bash
./pi setup-access
./pi status
./ender ready
```

Full remote-admin guide: [docs/REMOTE-ACCESS.md](docs/REMOTE-ACCESS.md)  
Cursor expansion ideas: [docs/CURSOR-STACK.md](docs/CURSOR-STACK.md)

## After upgrade

```bash
./pi status          # SSH admin
./ender ready        # printer API
./ender open --cam   # check camera
```
