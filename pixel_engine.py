"""
PixelCraft Engine v2
Pipeline A : Auto-Fill  — fully-coloured pixel art
Pipeline B : DIY Kit    — 3 sub-modes for professional paint-by-number output
  B1  diy_colored   : coloured cells + contrast number overlay  (digital/premium print)
  B2  diy_print     : white cells + bold numbers + legend       (physical A4/A3 kit)
  B3  diy_split     : separate grid sheet + legend card         (high-end packaged kit)
"""

import os, json, math
from PIL import Image, ImageDraw, ImageFont
import numpy as np

# ─────────────────────────────────────────────────────────────────────────────
# FONTS
# ─────────────────────────────────────────────────────────────────────────────
_FONT_BOLD    = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
_FONT_MED     = "/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf"
_FONT_REG     = "/usr/share/fonts/truetype/google-fonts/Poppins-Regular.ttf"
_FONT_FALLBACK= "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def _font(size, weight="bold"):
    paths = {
        "bold":   [_FONT_BOLD,  _FONT_FALLBACK],
        "medium": [_FONT_MED,   _FONT_BOLD, _FONT_FALLBACK],
        "regular":[_FONT_REG,   _FONT_FALLBACK],
    }
    for p in paths.get(weight, [_FONT_FALLBACK]):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()

# ─────────────────────────────────────────────────────────────────────────────
# COLOR UTILITIES
# ─────────────────────────────────────────────────────────────────────────────

def _luminance(rgb):
    r, g, b = [x / 255.0 for x in rgb]
    def lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)

def _ink(bg):
    """Return black or white — whichever reads better on bg."""
    return (10, 10, 10) if _luminance(bg) > 0.35 else (245, 245, 245)

def _hex(rgb):
    return "#%02x%02x%02x" % rgb

# ─────────────────────────────────────────────────────────────────────────────
# COLOR PALETTES
# ─────────────────────────────────────────────────────────────────────────────
COLOR_SCHEMES = {
    "original": None,
    "gameboy": [(15,56,15),(48,98,48),(139,172,15),(155,188,15)],
    "gameboy_pocket": [(0,0,0),(85,85,85),(170,170,170),(255,255,255)],
    "nes": [
        (84,84,84),(0,30,116),(8,16,144),(48,0,136),(68,0,100),(92,0,48),
        (84,4,0),(60,24,0),(32,42,0),(8,58,0),(0,64,0),(0,60,0),(0,50,60),
        (152,150,152),(8,76,196),(48,50,236),(92,30,228),(136,20,176),(160,20,100),
        (152,34,32),(120,60,0),(84,90,0),(40,114,0),(8,124,0),(0,118,40),(0,102,120),
        (236,238,236),(76,154,236),(120,124,236),(176,98,236),(228,84,236),(236,88,180),
        (236,106,100),(212,136,32),(160,170,0),(116,196,0),(76,208,32),(56,204,108),
        (56,180,204),(60,60,60),
    ],
    "pastel": [
        (255,179,186),(255,223,186),(255,255,186),(186,255,201),
        (186,225,255),(210,186,255),(255,186,255),(255,255,255),(200,200,200),
    ],
    "synthwave": [
        (26,0,51),(51,0,102),(102,0,153),(153,0,204),(204,0,255),
        (255,0,204),(255,51,102),(255,102,0),(255,204,0),(0,255,204),(0,204,255),(0,102,255),
    ],
    "solarized": [
        (0,43,54),(7,54,66),(88,110,117),(101,123,131),(131,148,150),(147,161,161),
        (238,232,213),(253,246,227),(181,137,0),(203,75,22),(220,50,47),(211,54,130),
        (108,113,196),(38,139,210),(42,161,152),(133,153,0),
    ],
    "monokai": [
        (39,40,34),(102,217,239),(166,226,46),(249,38,114),
        (174,129,255),(253,151,31),(255,255,255),(117,113,94),
    ],
    "earth": [
        (139,90,43),(101,67,33),(188,143,94),(222,184,135),(245,222,179),
        (107,142,35),(85,107,47),(34,139,34),(70,130,180),(135,206,235),(210,180,140),(160,82,45),
    ],
    "candy": [
        (255,0,128),(255,128,0),(255,255,0),(0,255,128),
        (0,128,255),(128,0,255),(255,64,64),(64,255,64),
    ],
    "noir": [
        (0,0,0),(32,32,32),(64,64,64),(96,96,96),(128,128,128),
        (160,160,160),(192,192,192),(224,224,224),(255,255,255),
    ],
    "warm_sunset": [
        (255,94,77),(255,154,0),(255,206,84),(255,237,160),
        (207,87,60),(161,54,35),(92,36,20),(30,15,10),
    ],
    "ocean": [
        (0,5,30),(0,20,80),(0,60,120),(0,119,182),(3,169,244),
        (100,210,255),(200,240,255),(255,255,255),(255,200,100),(255,160,50),
    ],
    "forest": [
        (10,30,10),(20,60,20),(40,100,40),(80,140,60),(120,180,80),
        (180,200,100),(220,210,140),(139,90,43),(80,50,20),(200,150,80),
    ],
    "retro_cga": [(0,0,0),(0,170,170),(170,0,170),(170,170,170)],
    "pico8": [
        (0,0,0),(29,43,83),(126,37,83),(0,135,81),(171,82,54),(95,87,79),
        (194,195,199),(255,241,232),(255,0,77),(255,163,0),(255,236,39),(0,228,54),
        (41,173,255),(131,118,156),(255,119,168),(255,204,170),
    ],
    "autumn": [
        (180,60,20),(220,100,30),(240,150,50),(250,190,80),
        (200,170,90),(140,120,60),(80,80,40),(40,40,20),
    ],
    "ice": [
        (220,240,255),(180,220,255),(140,200,255),(100,170,240),
        (60,130,200),(20,80,160),(0,40,120),(255,255,255),
    ],
    "lava": [
        (0,0,0),(40,0,0),(100,0,0),(200,30,0),
        (255,80,0),(255,150,0),(255,220,0),(255,255,200),
    ],
}

# ─────────────────────────────────────────────────────────────────────────────
# QUANTISATION (shared by all pipelines)
# ─────────────────────────────────────────────────────────────────────────────

def _quantize_adaptive(img_rgb, num_colors):
    q   = img_rgb.convert("P", palette=Image.ADAPTIVE, colors=num_colors)
    out = q.convert("RGB")
    pal = q.getpalette()
    used = sorted(set(q.getdata()))
    colors = []
    for i in used:
        if i * 3 + 2 < len(pal):
            colors.append((pal[i*3], pal[i*3+1], pal[i*3+2]))
    return out, colors[:num_colors]


def _quantize_palette(img_rgb, palette):
    arr = np.array(img_rgb, dtype=np.float32)
    h, w, _ = arr.shape
    p = np.array(palette, dtype=np.float32)
    result = np.zeros_like(arr, dtype=np.uint8)
    for py in range(h):
        for px in range(w):
            pix   = arr[py, px]
            dists = (0.299*(p[:,0]-pix[0])**2 +
                     0.587*(p[:,1]-pix[1])**2 +
                     0.114*(p[:,2]-pix[2])**2)
            result[py, px] = p[np.argmin(dists)].astype(np.uint8)
    return Image.fromarray(result, "RGB"), palette


def smart_quantize(img_rgb, num_colors, palette_name="original"):
    if palette_name != "original" and COLOR_SCHEMES.get(palette_name):
        pal = COLOR_SCHEMES[palette_name]
        if len(pal) > num_colors:
            step = max(1, len(pal) // num_colors)
            pal  = pal[::step][:num_colors]
        return _quantize_palette(img_rgb, pal)
    return _quantize_adaptive(img_rgb, num_colors)


def _prep(input_path, pixel_width, num_colors, palette_name):
    """Load → resize → quantize → return (pixels, color_map, new_w, new_h)."""
    img   = Image.open(input_path).convert("RGB")
    w, h  = img.size
    new_w = pixel_width
    new_h = max(1, int(pixel_width * h / w))
    small = img.resize((new_w, new_h), Image.LANCZOS)
    quant, _ = smart_quantize(small, num_colors, palette_name)
    px  = quant.load()
    color_map = {}
    for y in range(new_h):
        for x in range(new_w):
            c = px[x, y]
            if c not in color_map:
                color_map[c] = len(color_map) + 1
    return px, color_map, new_w, new_h


# ─────────────────────────────────────────────────────────────────────────────
# PIPELINE A — AUTO-FILL
# ─────────────────────────────────────────────────────────────────────────────

def pipeline_auto_fill(
    input_path, output_path,
    pixel_width=64, num_colors=16,
    cell_size=12, palette_name="original",
    show_grid=True, upscale=4,
):
    px, color_map, new_w, new_h = _prep(input_path, pixel_width, num_colors, palette_name)

    cw = new_w * cell_size
    ch = new_h * cell_size
    canvas = Image.new("RGB", (cw, ch), "white")
    draw   = ImageDraw.Draw(canvas)

    for y in range(new_h):
        for x in range(new_w):
            color = px[x, y]
            x0, y0 = x * cell_size, y * cell_size
            x1, y1 = x0 + cell_size - 1, y0 + cell_size - 1
            draw.rectangle([x0, y0, x1, y1], fill=color)
            if show_grid and cell_size >= 4:
                draw.rectangle([x0, y0, x1, y1], outline=(30, 30, 30, 60))

    if upscale > 1:
        canvas = canvas.resize((cw * upscale, ch * upscale), Image.NEAREST)

    canvas.save(output_path, "PNG")
    return {
        "pipeline": "auto_fill",
        "pixel_grid": f"{new_w}x{new_h}",
        "num_colors": len(color_map),
        "palette_name": palette_name,
        "colors": [{"id": v, "hex": _hex(k), "rgb": list(k)}
                   for k, v in sorted(color_map.items(), key=lambda i: i[1])],
        "output": os.path.basename(output_path),
    }


# ─────────────────────────────────────────────────────────────────────────────
# PIPELINE B1 — DIY COLOURED CELLS
# ─────────────────────────────────────────────────────────────────────────────

def pipeline_diy_colored(
    input_path, output_path,
    pixel_width=48, num_colors=14,
    cell_size=30, palette_name="original",
):
    px, color_map, new_w, new_h = _prep(input_path, pixel_width, num_colors, palette_name)
    n = len(color_map)

    LEGEND_COLS  = min(4, n)
    LEGEND_ROW_H = 54
    LEGEND_ROWS  = math.ceil(n / LEGEND_COLS)
    TITLE_H      = 52
    PAD          = 22

    cw = new_w * cell_size
    ch = new_h * cell_size + TITLE_H + PAD + LEGEND_ROWS * LEGEND_ROW_H + PAD

    canvas = Image.new("RGB", (cw, ch), (248, 248, 252))
    draw   = ImageDraw.Draw(canvas)

    fsize = max(7, int(cell_size * 0.38))
    f_num = _font(fsize, "bold")
    f_leg = _font(13,    "bold")
    f_sub = _font(11,    "regular")
    f_ttl = _font(17,    "bold")

    BORDER = (200, 200, 210)
    for y in range(new_h):
        for x in range(new_w):
            color = px[x, y]
            num   = color_map[color]
            x0    = x * cell_size
            y0    = y * cell_size
            x1, y1 = x0 + cell_size - 1, y0 + cell_size - 1

            draw.rectangle([x0, y0, x1, y1], fill=color, outline=BORDER)

            txt  = str(num)
            ink  = _ink(color)
            bb   = draw.textbbox((0, 0), txt, font=f_num)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            tx   = x0 + (cell_size - tw) // 2
            ty   = y0 + (cell_size - th) // 2 - 1
            shad = (0,0,0) if ink == (245,245,245) else (255,255,255)
            draw.text((tx+1, ty+1), txt, fill=(*shad, 100), font=f_num)
            draw.text((tx,   ty),   txt, fill=ink,          font=f_num)

    leg_top = new_h * cell_size
    draw.rectangle([0, leg_top, cw, ch], fill=(22, 22, 32))
    draw.text((PAD, leg_top + 14), "COLOR LEGEND", fill=(255,255,255), font=f_ttl)

    col_w   = cw // LEGEND_COLS
    ordered = sorted(color_map.items(), key=lambda kv: kv[1])
    SWATCH  = 30

    for i, (color, num) in enumerate(ordered):
        row = i // LEGEND_COLS
        col = i % LEGEND_COLS
        ix  = col * col_w + PAD
        iy  = leg_top + TITLE_H + row * LEGEND_ROW_H + 6

        draw.rectangle([ix, iy, ix+SWATCH, iy+SWATCH], fill=color, outline=(90,90,90))
        nb   = str(num)
        nbbb = draw.textbbox((0,0), nb, font=f_leg)
        nbw, nbh = nbbb[2]-nbbb[0], nbbb[3]-nbbb[1]
        draw.text((ix+(SWATCH-nbw)//2, iy+(SWATCH-nbh)//2-1), nb, fill=_ink(color), font=f_leg)

        r, g, b = color
        draw.text((ix+SWATCH+8, iy+1),  f"{num}  {_hex(color).upper()}", fill=(230,230,240), font=f_leg)
        draw.text((ix+SWATCH+8, iy+18), f"RGB {r},{g},{b}",              fill=(140,140,160), font=f_sub)

    canvas.save(output_path, "PNG", dpi=(300,300))
    return {
        "pipeline": "diy_colored",
        "pixel_grid": f"{new_w}x{new_h}",
        "num_colors": n,
        "palette_name": palette_name,
        "colors": [{"id": v, "hex": _hex(k), "rgb": list(k)} for k, v in ordered],
        "output": os.path.basename(output_path),
    }


# ─────────────────────────────────────────────────────────────────────────────
# PIPELINE B2 — DIY PRINT KIT
# ─────────────────────────────────────────────────────────────────────────────

def pipeline_diy_print(
    input_path, output_path,
    pixel_width=36, num_colors=14,
    cell_size=38, palette_name="original",
):
    px, color_map, new_w, new_h = _prep(input_path, pixel_width, num_colors, palette_name)
    n = len(color_map)

    MARGIN    = 30
    HEADER    = 58
    SWATCH    = 32
    LEG_ROW_H = 50
    LEG_COLS  = 4
    LEG_ROWS  = math.ceil(n / LEG_COLS)
    LEG_H     = 52 + LEG_ROWS * LEG_ROW_H + 20

    cw = new_w * cell_size + MARGIN * 2
    ch = new_h * cell_size + MARGIN * 2 + HEADER + LEG_H

    canvas = Image.new("RGB", (cw, ch), (255, 255, 255))
    draw   = ImageDraw.Draw(canvas)

    f_cell  = _font(max(9, int(cell_size * 0.42)), "bold")
    f_title = _font(16, "bold")
    f_leg   = _font(13, "bold")
    f_sub   = _font(10, "regular")
    f_head  = _font(11, "regular")

    draw.text((MARGIN, 12), "PIXEL ART PAINT KIT", fill=(15,15,15), font=f_title)
    draw.text((MARGIN, 36), f"{new_w}x{new_h} grid  ·  {n} colours", fill=(130,130,140), font=f_head)

    bar_w = (cw - MARGIN*2) // n
    for i, (color, _) in enumerate(sorted(color_map.items(), key=lambda kv: kv[1])):
        sx = MARGIN + i * bar_w
        draw.rectangle([sx, 52, sx+bar_w-1, 58], fill=color)

    bx0 = MARGIN-3
    by0 = MARGIN+HEADER-3
    bx1 = MARGIN+new_w*cell_size+3
    by1 = MARGIN+HEADER+new_h*cell_size+3
    draw.rectangle([bx0,by0,bx1,by1], outline=(20,20,20), width=3)

    for y in range(new_h):
        for x in range(new_w):
            color = px[x, y]
            num   = color_map[color]
            x0 = MARGIN + x * cell_size
            y0 = MARGIN + HEADER + y * cell_size
            x1 = x0 + cell_size
            y1 = y0 + cell_size

            bg = (250,251,255) if y % 2 == 0 else (255,255,255)
            draw.rectangle([x0,y0,x1,y1], fill=bg, outline=(175,175,195), width=1)

            txt  = str(num)
            bb   = draw.textbbox((0,0), txt, font=f_cell)
            tw, th = bb[2]-bb[0], bb[3]-bb[1]
            draw.text((x0+(cell_size-tw)//2, y0+(cell_size-th)//2-1), txt, fill=(20,20,20), font=f_cell)

    div_y = MARGIN+HEADER+new_h*cell_size+14
    draw.line([(MARGIN,div_y),(cw-MARGIN,div_y)], fill=(190,190,205), width=2)
    draw.text((MARGIN, div_y+8), "COLOR LEGEND", fill=(15,15,15), font=f_title)

    col_w   = (cw-MARGIN*2) // LEG_COLS
    ordered = sorted(color_map.items(), key=lambda kv: kv[1])

    for i, (color, num) in enumerate(ordered):
        row = i // LEG_COLS
        col = i % LEG_COLS
        ix  = MARGIN + col * col_w
        iy  = div_y + 48 + row * LEG_ROW_H

        draw.rectangle([ix,iy,ix+SWATCH,iy+SWATCH], fill=color, outline=(30,30,30), width=2)
        nb   = str(num)
        nbbb = draw.textbbox((0,0), nb, font=f_leg)
        nbw, nbh = nbbb[2]-nbbb[0], nbbb[3]-nbbb[1]
        draw.text((ix+(SWATCH-nbw)//2, iy+(SWATCH-nbh)//2-1), nb, fill=_ink(color), font=f_leg)

        r, g, b = color
        draw.text((ix+SWATCH+8, iy+2),  _hex(color).upper(), fill=(15,15,15),   font=f_leg)
        draw.text((ix+SWATCH+8, iy+20), f"R{r} G{g} B{b}",  fill=(110,110,120), font=f_sub)

    stripe_x = cw - MARGIN + 6
    sh = (new_h * cell_size) / max(n, 1)
    for i, (color, _) in enumerate(ordered):
        sy = MARGIN+HEADER+int(i*sh)
        ey = MARGIN+HEADER+int((i+1)*sh)
        draw.rectangle([stripe_x,sy,stripe_x+10,ey], fill=color)

    canvas.save(output_path, "PNG", dpi=(300,300))
    return {
        "pipeline": "diy_print",
        "pixel_grid": f"{new_w}x{new_h}",
        "num_colors": n,
        "palette_name": palette_name,
        "colors": [{"id": v, "hex": _hex(k), "rgb": list(k)} for k, v in ordered],
        "output": os.path.basename(output_path),
    }


# ─────────────────────────────────────────────────────────────────────────────
# PIPELINE B3 — DIY SPLIT (grid sheet + separate legend card)
# ─────────────────────────────────────────────────────────────────────────────

def pipeline_diy_split(
    input_path, grid_output, legend_output,
    pixel_width=32, num_colors=14,
    cell_size=44, palette_name="original",
):
    px, color_map, new_w, new_h = _prep(input_path, pixel_width, num_colors, palette_name)
    n = len(color_map)
    ordered = sorted(color_map.items(), key=lambda kv: kv[1])

    # PAGE 1: GRID
    MARGIN = 34
    HEADER = 62
    FOOTER = 36

    gw = new_w * cell_size + MARGIN * 2
    gh = new_h * cell_size + MARGIN * 2 + HEADER + FOOTER

    grid_img = Image.new("RGB", (gw, gh), (255, 255, 255))
    gdraw    = ImageDraw.Draw(grid_img)

    f_big  = _font(20, "bold")
    f_sm   = _font(11, "regular")
    f_cell = _font(max(10, int(cell_size * 0.40)), "bold")

    gdraw.text((MARGIN, 12), "PIXEL ART PAINT KIT", fill=(15,15,15), font=f_big)
    gdraw.text((MARGIN, 38), f"{new_w}x{new_h} grid  ·  {n} colours  ·  See legend card",
               fill=(140,140,150), font=f_sm)

    bar_w = (gw - MARGIN*2) // n
    for i, (color, _) in enumerate(ordered):
        sx = MARGIN + i * bar_w
        gdraw.rectangle([sx,54,sx+bar_w-1,62], fill=color)

    gdraw.rectangle(
        [MARGIN-3, MARGIN+HEADER-3, gw-MARGIN+3, MARGIN+HEADER+new_h*cell_size+3],
        outline=(15,15,15), width=3,
    )

    for y in range(new_h):
        for x in range(new_w):
            color = px[x, y]
            num   = color_map[color]
            x0 = MARGIN + x * cell_size
            y0 = MARGIN + HEADER + y * cell_size
            x1 = x0 + cell_size
            y1 = y0 + cell_size

            bg = (247,249,254) if y % 2 == 0 else (255,255,255)
            gdraw.rectangle([x0,y0,x1,y1], fill=bg, outline=(180,180,198), width=1)

            txt  = str(num)
            bb   = gdraw.textbbox((0,0), txt, font=f_cell)
            tw, th = bb[2]-bb[0], bb[3]-bb[1]
            gdraw.text((x0+(cell_size-tw)//2, y0+(cell_size-th)//2-1), txt, fill=(22,22,22), font=f_cell)

    foot_y = gh - FOOTER + 4
    gdraw.line([(MARGIN,foot_y-6),(gw-MARGIN,foot_y-6)], fill=(210,210,220), width=1)
    gdraw.text((MARGIN,foot_y), "PixelCraft Studio", fill=(180,180,190), font=f_sm)

    grid_img.save(grid_output, "PNG", dpi=(300,300))

    # PAGE 2: LEGEND CARD
    COLS   = 3
    ROWS   = math.ceil(n / COLS)
    CARD_W = 250
    CARD_H = 112
    LPAD   = 20
    HEAD_H = 72

    lw = COLS * CARD_W + LPAD * 2
    lh = HEAD_H + ROWS * CARD_H + LPAD

    leg_img = Image.new("RGB", (lw, lh), (18, 18, 26))
    ldraw   = ImageDraw.Draw(leg_img)

    f_ltitle = _font(22, "bold")
    f_lsub   = _font(12, "regular")
    f_lnum   = _font(30, "bold")
    f_lhex   = _font(13, "bold")
    f_lrgb   = _font(11, "regular")
    f_lhint  = _font(10, "regular")

    for row_px in range(HEAD_H):
        v = 18 + int(row_px / HEAD_H * 14)
        ldraw.line([(0,row_px),(lw,row_px)], fill=(v, v, v+10))

    ldraw.text((LPAD, 12), "COLOR LEGEND",           fill=(255,255,255), font=f_ltitle)
    ldraw.text((LPAD, 46), f"{n} colours  ·  Match numbers on your grid",
               fill=(155,155,175), font=f_lsub)

    for i, (color, num) in enumerate(ordered):
        row = i // COLS
        col = i % COLS
        cx  = LPAD + col * CARD_W
        cy  = HEAD_H + row * CARD_H + LPAD // 2

        ldraw.rectangle([cx+3,cy+3,cx+CARD_W-3,cy+CARD_H-3], fill=(26,26,36), outline=(50,50,65), width=1)
        ldraw.rectangle([cx+8,cy+8,cx+92,cy+CARD_H-8], fill=color)

        nb   = str(num)
        nbbb = ldraw.textbbox((0,0), nb, font=f_lnum)
        nbw, nbh = nbbb[2]-nbbb[0], nbbb[3]-nbbb[1]
        ldraw.text((cx+8+(84-nbw)//2, cy+8+(CARD_H-16-nbh)//2), nb, fill=_ink(color), font=f_lnum)

        r, g, b = color
        ldraw.text((cx+98, cy+14), _hex(color).upper(),       fill=(225,225,238), font=f_lhex)
        ldraw.text((cx+98, cy+34), f"R {r}  G {g}  B {b}",  fill=(145,145,162), font=f_lrgb)
        ldraw.text((cx+98, cy+54), "□ Not painted   ✓ Done", fill=(75,75,90),    font=f_lhint)

    leg_img.save(legend_output, "PNG", dpi=(300,300))

    return {
        "pipeline": "diy_split",
        "pixel_grid": f"{new_w}x{new_h}",
        "num_colors": n,
        "palette_name": palette_name,
        "colors": [{"id": v, "hex": _hex(k), "rgb": list(k)} for k, v in ordered],
        "grid_output":   os.path.basename(grid_output),
        "legend_output": os.path.basename(legend_output),
    }


# ─────────────────────────────────────────────────────────────────────────────
# UNIFIED DIY ENTRY-POINT  (used by app.py and CLI)
# ─────────────────────────────────────────────────────────────────────────────

def pipeline_diy_kit(input_path, output_path, diy_mode="colored", **kwargs):
    """
    diy_mode options:
      "colored" — coloured cells, number overlay         (default / digital product)
      "print"   — white cells, large numbers, legend     (physical A4 print kit)
      "split"   — grid sheet + separate legend card      (premium boxed kit)
    """
    if diy_mode == "print":
        return pipeline_diy_print(input_path, output_path, **kwargs)
    if diy_mode == "split":
        stem   = os.path.splitext(output_path)[0]
        legend = stem + "_legend.png"
        return pipeline_diy_split(input_path, output_path, legend, **kwargs)
    return pipeline_diy_colored(input_path, output_path, **kwargs)


# ─────────────────────────────────────────────────────────────────────────────
# BATCH PROCESSING
# ─────────────────────────────────────────────────────────────────────────────

def batch_process(input_dir, output_dir, pipeline="both", diy_mode="colored", **kwargs):
    os.makedirs(os.path.join(output_dir, "auto"), exist_ok=True)
    os.makedirs(os.path.join(output_dir, "diy"),  exist_ok=True)

    results = []
    exts    = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

    for fname in os.listdir(input_dir):
        if os.path.splitext(fname)[1].lower() not in exts:
            continue
        inp  = os.path.join(input_dir, fname)
        stem = os.path.splitext(fname)[0]
        entry = {"file": fname, "results": {}}

        if pipeline in ("auto", "both"):
            out = os.path.join(output_dir, "auto", f"{stem}_auto.png")
            try:
                entry["results"]["auto"] = pipeline_auto_fill(inp, out, **kwargs)
            except Exception as e:
                entry["results"]["auto"] = {"error": str(e)}

        if pipeline in ("diy", "both"):
            out = os.path.join(output_dir, "diy", f"{stem}_diy.png")
            diy_kw = {k: v for k, v in kwargs.items()
                      if k in ("pixel_width","num_colors","cell_size","palette_name")}
            try:
                entry["results"]["diy"] = pipeline_diy_kit(inp, out, diy_mode=diy_mode, **diy_kw)
            except Exception as e:
                entry["results"]["diy"] = {"error": str(e)}

        results.append(entry)

    manifest = os.path.join(output_dir, "batch_manifest.json")
    with open(manifest, "w") as f:
        json.dump(results, f, indent=2)

    return results
