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

## Recommended: fresh OctoPi flash

1. Download [Raspberry Pi Imager](https://www.raspberrypi.com/software/)
2. Choose OS → **Other specific-purpose OS** → **3D printing** → **OctoPi** → **stable**  
   (OctoPi 1.1.0 + OctoPrint 2.0.2)
3. If you use the **Pi Camera ribbon cable**, prefer **Stable OctoPi with New Camera Stack** (better cam support)
4. Flash a new/spare SD card (keep the old card as rollback)
5. Boot Pi, open `http://octopi.local` (or the new IP)
6. Restore settings: OctoPrint → Settings → Backup & Restore → restore from the tarball/extracted config, or re-enter user + printer profile
7. Update `.env` in this project with the new URL / API key

## After upgrade

```bash
source .venv/bin/activate
# edit .env if IP/API key changed
octo status
```

Change the default Raspberry Pi password on the new image before you leave the Pi on the network.
