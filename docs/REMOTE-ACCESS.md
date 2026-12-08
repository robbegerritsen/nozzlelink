# Remote access so Cursor can manage the Pi

Once this is set up, Cursor can SSH in and install/update software with:

```bash
./pi status
./pi apt-update
./pi install git curl htop
./pi run "sudo systemctl restart octoprint"
```

## What you want

| Layer | Purpose |
|-------|---------|
| **SSH + key** | Cursor installs packages, edits configs, restarts services |
| **Tailscale** (optional) | Same access when you’re not on home Wi‑Fi |
| **OctoPrint API** (`./ender`) | Printer control (jog, print, cool) |

Do **not** port-forward SSH to the public internet. Use LAN and/or Tailscale.

## On the other PC — flash with SSH enabled

1. Raspberry Pi Imager → OctoPi (prefer **New Camera Stack**)
2. Click the **gear** before writing:
   - Enable **SSH**
   - Set username + **strong password** (save it)
   - Wi‑Fi if needed
   - Hostname e.g. `octopi`
3. Write SD → boot Pi on your network

## On this Mac — wire Cursor access

1. Put host + user in `.env`:

```env
PI_HOST=192.168.x.x
PI_USER=pi
PI_PASS=the_password_you_set_in_imager
```

(Find IP in router or try `octopi.local`.)

2. Install key (one time after each reflash):

```bash
chmod +x pi
./pi setup-access
```

3. Test:

```bash
./pi status
./pi run "uname -a"
```

After key login works, you can remove `PI_PASS` from `.env`.

## Away from home (Tailscale)

```bash
./pi tailscale
# complete login URL once in browser
```

Then set `PI_HOST` to the Tailscale IP (100.x.x.x) and Cursor keeps working remotely.

## Security checklist

- [ ] Custom password from Imager (not `raspberry`)
- [ ] SSH key login works (`./pi status`)
- [ ] `PI_PASS` removed from `.env` after key setup
- [ ] Private key stays in `.ssh/ender_pi` (gitignored)
- [ ] No router port-forward for port 22
- [ ] Tailscale only if you need off-LAN access

## After access works — tell Cursor

Examples you can ask:

- “Update apt packages on the Pi”
- “Install ffmpeg and check the camera”
- “Restart OctoPrint”
- “Install Tailscale and show the login URL”
