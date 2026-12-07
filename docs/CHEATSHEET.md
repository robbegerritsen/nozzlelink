# Cheatsheet — fastest controls

From the project folder:

```bash
./ender status
./ender ready          # connect + status
./ender home
./ender center
./ender zmax
./ender park           # Z max + center
./ender cool           # nozzle + bed + fan off
./ender jog -x 10 -y 5
./ender jog -z 250 --absolute
./ender gcode "M114"
./ender heat --tool 200 --bed 60
./ender files
./ender open           # browser → OctoPrint
./ender open --cam     # browser → webcam
```

Or via Make:

```bash
make status
make ready
make home
make park
make cool
make open
```

## Safety

- Clear the bed before `home` / `jog` / `park`
- Homing hits endstops — keep hands clear
- `cool` only sets targets to 0; metal stays hot for a while
- Camera stream may be broken on current OctoPi (see `docs/HARDWARE.md`)
