# Hardware notes

Fill these in for your own printer. Keep the real URL, API key, and passwords in `.env`, which is gitignored.

| Item | Example |
|------|---------|
| Printer | Creality Ender 3 Pro |
| Host | Raspberry Pi running OctoPi |
| Serial | `/dev/ttyUSB0` at `115200` |
| Volume | `220 × 220 × 250` mm |
| OctoPrint URL | `http://octopi.local` |
| Webcam | `http://octopi.local/webcam/?action=stream` |

Set the matching values in `.env`:

- `OCTOPRINT_URL`
- `OCTOPRINT_API_KEY`
- `PRINTER_PORT` and `PRINTER_BAUD`
- `BED_WIDTH`, `BED_DEPTH`, `BED_HEIGHT`

Change the default Raspberry Pi password on a new image before exposing the Pi on your network. See [UPGRADE.md](../UPGRADE.md) if the OctoPi image is too old to update in place.
