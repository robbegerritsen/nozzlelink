# Cursor + OctoPi expansion stack

Goal: modern OctoPi for the printer, plus a thin “robot brain” on the Pi that Cursor can drive — without overloading a **Pi 3B (1 GB RAM)**.

## Recommended architecture

```
┌──────────────────────────── Mac / Cursor ────────────────────────────┐
│  ./ender CLI · scripts · AI handwriting → G-code · this repo         │
└───────────────────────────┬──────────────────────────────────────────┘
                            │ LAN (or Tailscale later)
                            ▼
┌──────────────────────────── Raspberry Pi 3B ─────────────────────────┐
│  1. OctoPrint (+ camera)     print / jog / upload / webcam            │
│  2. Optional: Tailscale      control from anywhere securely           │
│  3. Optional: small API      custom macros Cursor can call            │
│  Avoid on Pi 3B: heavy Docker stacks, LLMs, Home Assistant full       │
└──────────────────────────────────────────────────────────────────────┘
```

**AI stays on Cursor/Mac.** The Pi executes motion, files, camera, and small automations.

## What to flash (other PC)

Use [Raspberry Pi Imager](https://www.raspberrypi.com/software/) on the PC that has the SD card:

1. **Device:** Raspberry Pi 3
2. **OS:** Other specific-purpose OS → 3D printing → **OctoPi**
   - Prefer **Stable OctoPi with New Camera Stack** (your CSI cam was broken on the old stack)
   - Otherwise **stable** (OctoPi 1.1 + OctoPrint 2.x)
3. **Gear icon (settings) before write:**
   - enable SSH
   - set username/password (don’t leave `pi`/`raspberry`)
   - configure Wi‑Fi if not using Ethernet
   - set hostname e.g. `octopi`
4. Write → eject → put card in Pi → boot
5. Open `http://octopi.local` (or check router for new IP)
6. Create OctoPrint admin user → copy **API key** into this repo’s `.env`
7. Restore from `backup/octopi-2026-12-07/` if the new UI accepts it; otherwise re-add printer profile (220×220×250, `/dev/ttyUSB0`, 115200)

Keep the **old SD card** as rollback.

## Extra software you *can* add (good for Cursor)

| Add-on | Why | Pi 3B OK? |
|--------|-----|-----------|
| **OctoPrint plugins** (Themeify, Exclude Region, etc.) | nicer UI / print helpers | Yes |
| **Tailscale** | Cursor/phone control away from home without opening ports | Yes |
| **Small FastAPI/`pi-agent`** | custom endpoints: park, plot note, fan show | Yes if tiny |
| **Samba / SFTP** | drop G-code from Mac easily | Yes |
| **Docker** | only 1 light container max | Borderline |
| **Home Assistant / Frigate / LLMs** | too heavy | No on 3B |

### Nice “Cursor can do more” extras

1. **Tailscale** on Pi + Mac → `./ender` works remotely with the Tailscale IP  
2. **`pi-agent`** (optional microservice) → one HTTP API for macros Cursor calls often  
3. **Plotter pipeline on Mac** → generate G-code here, `./ender upload … --print` to Pi  
4. Later: second machine/NAS if you want big services; keep the Pi printer-focused

## After flash — wire this repo

```bash
cd "/path/to/3D-printer"
# edit .env:
#   OCTOPRINT_URL=http://NEW_IP_OR_octopi.local
#   OCTOPRINT_API_KEY=...
./ender ready
./ender status
./ender open --cam    # verify camera on new stack
```

Optional post-install on the Pi (SSH):

```bash
# example — Tailscale
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
```

## Do you need OctoPi *and* another full server?

- **Same Pi:** OctoPrint + 1–2 light extras = good  
- **Another server** (old PC / NAS / second Pi): put AI, dashboards, media, databases there; leave printer control on OctoPi  
- **Not recommended:** replace OctoPi with random “all-in-one” stacks on the 3B — OctoPrint is still the best host for an Ender

## Success checklist

- [ ] New image boots, SSH works with *your* password  
- [ ] OctoPrint connects to Ender (`./ender ready`)  
- [ ] Webcam shows a real picture  
- [ ] `.env` updated; `./ender park` / `cool` work  
- [ ] Backup of new API key stored only in `.env`  
- [ ] (Optional) Tailscale up for remote Cursor sessions  
