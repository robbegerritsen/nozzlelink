---
name: print-model
description: >-
  Finds, downloads, prepares, and prints a 3D model on the Ender 3 Pro via
  OctoPrint when the user says "print a …", "print me a …", "download and print",
  or asks for the right STL/3MF from Printables, Thingiverse, MakerWorld, or
  GitHub. Use for model search, free STL download, slicing/G-code prep, upload,
  and starting a print with ./ender.
---

# Print a model (Ender 3 Pro)

When the user says **print a …** (or similar), run this workflow end-to-end unless they only asked to search.

## Printer context

- Project root has `./ender` (OctoPrint) and `./pi` (SSH).
- Bed: **220×220×250** mm. Prefer models that fit with margin.
- Default material assumption: **PLA** (nozzle 200°C, bed 60°C) unless user says otherwise.
- First-layer safety: keep a small **Z clearance** (~0.2–0.3 mm) if generating G-code here; bed was scraping when too low.
- Camera may be broken — do not block on webcam.

## Source priority (free, no paywall)

Try in order; skip paid-only results:

1. **GitHub** public repos / raw STL/3MF (most reliable for agent download)
2. **Thingiverse** free models (download may need user help if login/Cloudflare)
3. **Printables** free models (often needs user login for download)
4. **MakerWorld** free models (often needs user login)
5. If download is blocked: ask user to save the file into `models/<slug>/` and continue

Never buy models or bypass paywalls. Prefer remix-friendly licenses (CC).

Search tips: include `STL`, `3D printable`, size constraints (`keychain`, `miniature`), and `supports: no` when possible.

## Workflow

Copy and track:

```
Print progress:
- [ ] 1. Clarify object + constraints
- [ ] 2. Search free sources
- [ ] 3. Pick best fit (explain why)
- [ ] 4. Download into models/
- [ ] 5. Prepare G-code / slice
- [ ] 6. Upload + select on OctoPrint
- [ ] 7. Start only if user intent is to print now
- [ ] 8. Report status + cancel command
```

### 1. Clarify (only if missing)

Infer when obvious. Ask only for blockers:

- Size limit? (default: fits bed, keychain-scale if they said keychain)
- Filament? (default PLA)
- Must be support-free?

### 2–3. Search and pick

- Use WebSearch / browser to find **2–4** candidates.
- Pick one that is: printable on Ender, reasonable size, few/no supports, free download.
- Tell the user the chosen model name, source URL, and why in one short paragraph.

### 4. Download

Save under:

```
models/<short-slug>/
  source.txt          # URL + title + license if known
  <model>.stl|3mf
```

Prefer direct file URLs. For GitHub, use raw URLs.

Helper (optional):

```bash
python3 .cursor/skills/print-model/scripts/fetch_model.py "<url>" "models/<slug>/"
```

If the site requires login: stop download, give the user the link, wait for the file in `models/`.

### 5. Prepare for this printer

Preferred order:

1. If project already has a G-code generator pattern for simple shapes, reuse it.
2. Else if a slicer CLI exists on the machine, slice for Ender 3 Pro (0.4 nozzle, 0.28 or 0.2 layer, PLA).
3. Else ask user to export G-code from their slicer into `models/<slug>/`, **or** generate simple toolpaths only for flat/2.5D objects.

Always set sensible placement (bed center) and avoid digging into the mat (Z offset / first layer height).

### 6–7. Upload and print

```bash
./ender ready
./ender upload "models/<slug>/<file>.gcode" --select
./ender start          # only when user asked to print, not merely download
./ender status
```

If they said “print a …” → **start after upload** unless bed/filament risk is unclear — then confirm in one line.

### 8. Report

Include:

- Model + source link
- Local path
- Temps / estimated size
- OctoPrint state
- Cancel: `./ender cancel`

## Intent mapping

| User says | Do |
|-----------|----|
| print a X | search → download → prepare → upload → **start** |
| find / download a X | search → download → stop before start |
| print this URL / file | skip search → prepare → upload → start |
| cancel | `./ender cancel` && `./ender cool` |

## Quality bar for the “right model”

Prefer models that match the request correctly (shape, scale, keychain hole if needed), are marked 3D printable, and have community makes/likes when available. Avoid huge sculptures, resin-only, or multi-color plate packs unless asked.

## Extra reference

- Source notes: [sources.md](sources.md)
- Printer commands: [docs/CHEATSHEET.md](../../../docs/CHEATSHEET.md)
