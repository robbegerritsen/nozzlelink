# Hardware notes

Keep secrets in `.env` (gitignored). Record your real URL, API key, and SSH host only there — or in `docs/LOCAL.md` (also gitignored).

| Item | Example |
|------|---------|
| Printer | Creality Ender 3 Pro |
| Host | Raspberry Pi 3B + OctoPi |
| Serial | `/dev/ttyUSB0` @ `115200` |
| Volume | `220 × 220 × 250` mm |
| OctoPrint URL | `http://octopi.local` |
| Webcam | `http://octopi.local/webcam/?action=stream` |

## Camera (OctoPi camera-streamer / libcamera)

If the Pi detects the sensor (`rpicam-hello --list-cameras`) but snapshots time out with “Camera frontend has timed out”, reseat the CSI ribbon (power off first):

1. Lift the black clip on the Pi CSI connector  
2. Reseat the cable fully; on Pi 3, metal contacts face the **HDMI** side  
3. Lock the clip; repeat on the camera module  
4. Power on and retest  

Software config lives in `/etc/camera-streamer.conf.d/libcamera.conf` on OctoPi.
