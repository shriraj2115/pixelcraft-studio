#!/usr/bin/env python3
"""
PixelCraft CLI v2 — Headless batch processor.

Usage:
  # Both pipelines, DIY coloured mode
  python pixelcraft_cli.py -i photo.jpg -o out/

  # DIY print kit only (white cells, A4 print-ready)
  python pixelcraft_cli.py -i photo.jpg -o out/ --pipeline diy --diy-mode print

  # DIY split kit (grid sheet + legend card)
  python pixelcraft_cli.py -i photo.jpg -o out/ --pipeline diy --diy-mode split

  # Batch folder, synthwave palette
  python pixelcraft_cli.py -i photos/ -o out/ --palette synthwave

  # List all palettes
  python pixelcraft_cli.py --list-palettes
"""

import argparse, os, sys, json
from pixel_engine import pipeline_auto_fill, pipeline_diy_kit, batch_process, COLOR_SCHEMES

def main():
    p = argparse.ArgumentParser(description="PixelCraft Studio CLI", epilog=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-i","--input",  required=True, help="Image file or folder")
    p.add_argument("-o","--output", required=True, help="Output directory")
    p.add_argument("--pipeline",   choices=["auto","diy","both"], default="both")
    p.add_argument("--diy-mode",   choices=["colored","print","split"], default="colored",
                   help="DIY kit style: colored=colour-filled cells, print=white cells A4, split=grid+legend card")
    p.add_argument("--width",  type=int, default=48,  help="Pixel grid width (default 48)")
    p.add_argument("--colors", type=int, default=12,  help="Number of colours (default 12)")
    p.add_argument("--cell",   type=int, default=20,  help="Cell size px (default 20)")
    p.add_argument("--palette",default="original", choices=list(COLOR_SCHEMES.keys()))
    p.add_argument("--no-grid",action="store_true",   help="Disable grid in auto-fill")
    p.add_argument("--list-palettes", action="store_true")
    args = p.parse_args()

    if args.list_palettes:
        print("\nAvailable palettes:")
        for n,c in COLOR_SCHEMES.items():
            print(f"  {n:<20} {'adaptive' if not c else str(len(c))+' colors'}")
        return

    os.makedirs(args.output, exist_ok=True)
    diy_mode = args.diy_mode

    # BATCH
    if os.path.isdir(args.input):
        print(f"\n📦 Batch: {args.input}  |  diy-mode: {diy_mode}")
        results = batch_process(
            args.input, args.output,
            pipeline=args.pipeline, diy_mode=diy_mode,
            pixel_width=args.width, num_colors=args.colors,
            cell_size=args.cell, palette_name=args.palette,
        )
        ok = sum(1 for r in results if r.get("results"))
        print(f"✅ {ok}/{len(results)} processed  →  {args.output}/batch_manifest.json")
        return

    # SINGLE
    if not os.path.isfile(args.input):
        print(f"❌ Not found: {args.input}"); sys.exit(1)

    stem = os.path.splitext(os.path.basename(args.input))[0]
    print(f"\n🎨 {args.input}  |  palette:{args.palette}  colors:{args.colors}  width:{args.width}")

    if args.pipeline in ("auto","both"):
        out = os.path.join(args.output, f"{stem}_auto.png")
        m = pipeline_auto_fill(args.input, out,
            pixel_width=args.width, num_colors=args.colors,
            cell_size=args.cell, palette_name=args.palette,
            show_grid=not args.no_grid)
        print(f"✅ Auto-Fill  →  {out}  [{m['pixel_grid']}, {m['num_colors']} colours]")

    if args.pipeline in ("diy","both"):
        diy_w = min(args.width, 48)
        out   = os.path.join(args.output, f"{stem}_diy.png")
        m = pipeline_diy_kit(args.input, out, diy_mode=diy_mode,
            pixel_width=diy_w, num_colors=args.colors,
            cell_size=args.cell, palette_name=args.palette)
        print(f"✅ DIY ({diy_mode})  →  {out}  [{m['pixel_grid']}, {m['num_colors']} colours]")
        if diy_mode == "split":
            leg = os.path.splitext(out)[0] + "_legend.png"
            print(f"   Legend card  →  {leg}")

    # metadata
    meta_path = os.path.join(args.output, f"{stem}_meta.json")
    with open(meta_path,"w") as f: json.dump(m, f, indent=2)
    print(f"📋 Meta  →  {meta_path}")

if __name__ == "__main__":
    main()
