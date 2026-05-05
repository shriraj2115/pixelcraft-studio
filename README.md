# 🎨 PixelCraft Studio

Professional pixel art generator for your business — turn any image into pixel art with **two pipelines**:

| Pipeline | Output | Use case |
|----------|--------|----------|
| **Auto-Fill** | Fully colored, upscaled pixel art PNG | Digital sales, framed prints, NFT-ready |
| **DIY Kit** | Numbered paint-by-number grid + legend | Physical DIY craft kit fulfillment |

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the web app (local)
python app.py

# 3. Open in browser
#    http://127.0.0.1:5000
```

---

## CLI Usage (headless / automation)

```bash
# Single image — both pipelines
python pixelcraft_cli.py -i photo.jpg -o outputs/

# DIY kit only with NES palette
python pixelcraft_cli.py -i photo.jpg -o outputs/ --pipeline diy --palette nes

# Batch folder — auto-fill only
python pixelcraft_cli.py -i client_photos/ -o outputs/ --pipeline auto --palette synthwave

# See all palette options
python pixelcraft_cli.py --list-palettes
```

---

## Available Color Palettes (20+)

| Palette | Colors | Best for |
|---------|--------|----------|
| `original` | adaptive | Natural photos |
| `gameboy` | 4 | Retro gaming |
| `gameboy_pocket` | 4 | Minimalist B&W |
| `nes` | 64 | Classic 8-bit |
| `pico8` | 16 | Game jam art |
| `retro_cga` | 4 | Ultra retro |
| `pastel` | 9 | Soft portraits |
| `synthwave` | 12 | Neon/80s vibes |
| `solarized` | 16 | Code-inspired |
| `monokai` | 8 | Dark theme |
| `noir` | 9 | Black & white |
| `earth` | 12 | Landscapes |
| `candy` | 8 | Bright pop art |
| `warm_sunset` | 8 | Golden hour |
| `ocean` | 10 | Beach/water |
| `forest` | 10 | Nature |
| `autumn` | 8 | Fall scenes |
| `ice` | 8 | Cool/winter |
| `lava` | 8 | Fire/dramatic |

---

## Project Structure

```
pixelcraft/
├── app.py              ← Flask web server
├── pixel_engine.py     ← Core processing engine
├── pixelcraft_cli.py   ← CLI for automation
├── requirements.txt
├── uploads/            ← Incoming images (auto-cleaned)
├── outputs/
│   ├── auto/           ← Auto-fill PNG outputs
│   ├── diy/            ← DIY kit PNG outputs
│   └── batch_*.zip     ← Batch download archives
└── templates/
    └── index.html      ← Web UI
```

---

## Business Workflow

### Client Order Flow
1. Client sends photo (email / web upload form)
2. Drop into `uploads/` and run CLI:
   ```bash
   python pixelcraft_cli.py -i client_photo.jpg -o orders/client_123/ --pipeline both --palette original --colors 16
   ```
3. Send `_auto.png` as digital download
4. Send `_diy.png` to print shop for physical kit

### Batch Processing (10+ orders at once)
```bash
# Put all client photos in one folder
python pixelcraft_cli.py -i batch_folder/ -o batch_output/ --pipeline both
# batch_manifest.json lists all results
```

---

## Tuning Guide

| Setting | Small | Large |
|---------|-------|-------|
| `--width` | 16–32 (retro, blocky) | 64–128 (detailed) |
| `--colors` | 4–8 (classic look) | 16–32 (photorealistic) |
| `--cell` | 8–12 (small output) | 24–40 (big printable) |

**DIY Kit tip:** Keep `--width` ≤ 48 so numbers are readable. Use `--cell 28` or larger for physical printing at A4/A3.
