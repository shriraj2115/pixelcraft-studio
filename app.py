"""
PixelCraft Studio — Flask Web App v2
Now supports 3 DIY sub-modes: colored / print / split
"""

import os, json, uuid, zipfile
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from pixel_engine import (
    pipeline_auto_fill,
    pipeline_diy_kit,
    batch_process,
    COLOR_SCHEMES,
)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

# Railway/cloud = read-only project dir, use /tmp instead
_CLOUD = os.environ.get("RAILWAY_ENVIRONMENT") or os.environ.get("RENDER")
_BASE  = "/tmp/pixelcraft" if _CLOUD else "."

app.config["UPLOAD_FOLDER"] = os.path.join(_BASE, "uploads")
app.config["OUTPUT_FOLDER"] = os.path.join(_BASE, "outputs")

ALLOWED_EXT = {"png", "jpg", "jpeg", "webp", "bmp"}

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
os.makedirs(os.path.join(app.config["OUTPUT_FOLDER"], "auto"), exist_ok=True)
os.makedirs(os.path.join(app.config["OUTPUT_FOLDER"], "diy"),  exist_ok=True)


def allowed(fname):
    return "." in fname and fname.rsplit(".", 1)[1].lower() in ALLOWED_EXT


# ─────────────────────────────────────────────────────────────────────────────
# ERROR HANDLERS
# ─────────────────────────────────────────────────────────────────────────────

@app.errorhandler(413)
def too_large(e):
    return jsonify({"error": "File too large. Max 20MB."}), 413

@app.errorhandler(500)
def server_error(e):
    return jsonify({"error": "Server error — please try again."}), 500

@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Not found."}), 404

# ─────────────────────────────────────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/health")
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/")
def index():
    return render_template("index.html", palettes=list(COLOR_SCHEMES.keys()))


@app.route("/api/process", methods=["POST"])
def process():
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400

    file = request.files["image"]
    if not file.filename or not allowed(file.filename):
        return jsonify({"error": "Invalid file type"}), 400

    # ── read all form params ─────────────────────────────────────────────────
    pipeline    = request.form.get("pipeline",    "both")
    diy_mode    = request.form.get("diy_mode",    "colored")   # NEW
    pixel_width = int(request.form.get("pixel_width", 48))
    num_colors  = int(request.form.get("num_colors",  12))
    cell_size   = int(request.form.get("cell_size",   20))
    palette     = request.form.get("palette",  "original")
    show_grid   = request.form.get("show_grid", "true") == "true"

    # ── save upload ──────────────────────────────────────────────────────────
    uid   = uuid.uuid4().hex[:8]
    fname = secure_filename(file.filename)
    stem  = Path(fname).stem
    input_path = os.path.join(app.config["UPLOAD_FOLDER"], f"{uid}_{fname}")
    file.save(input_path)

    results = {}

    try:
        # AUTO-FILL
        if pipeline in ("auto", "both"):
            out_path = os.path.join(app.config["OUTPUT_FOLDER"], "auto",
                                    f"{uid}_{stem}_auto.png")
            meta = pipeline_auto_fill(
                input_path, out_path,
                pixel_width=pixel_width, num_colors=num_colors,
                cell_size=cell_size, palette_name=palette, show_grid=show_grid,
            )
            meta["url"] = f"/output/auto/{os.path.basename(out_path)}"
            results["auto"] = meta

        # DIY KIT — pass diy_mode through
        if pipeline in ("diy", "both"):
            out_path = os.path.join(app.config["OUTPUT_FOLDER"], "diy",
                                    f"{uid}_{stem}_diy.png")
            meta = pipeline_diy_kit(
                input_path, out_path,
                diy_mode=diy_mode,                           # NEW
                pixel_width=min(pixel_width, 48),
                num_colors=num_colors,
                cell_size=cell_size,
                palette_name=palette,
            )
            meta["url"] = f"/output/diy/{os.path.basename(out_path)}"

            # For split mode a second legend file is also produced
            if diy_mode == "split":
                stem_out = os.path.splitext(out_path)[0]
                legend_file = stem_out + "_legend.png"
                if os.path.exists(legend_file):
                    meta["legend_url"] = f"/output/diy/{os.path.basename(legend_file)}"

            results["diy"] = meta

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify({"success": True, "uid": uid, "stem": stem, "results": results})


@app.route("/api/batch", methods=["POST"])
def batch():
    if "images" not in request.files:
        return jsonify({"error": "No images uploaded"}), 400

    files       = request.files.getlist("images")
    pipeline    = request.form.get("pipeline",    "both")
    diy_mode    = request.form.get("diy_mode",    "colored")   # NEW
    pixel_width = int(request.form.get("pixel_width", 48))
    num_colors  = int(request.form.get("num_colors",  12))
    cell_size   = int(request.form.get("cell_size",   20))
    palette     = request.form.get("palette",  "original")

    uid          = uuid.uuid4().hex[:8]
    batch_input  = os.path.join(app.config["UPLOAD_FOLDER"], f"batch_{uid}")
    batch_output = os.path.join(app.config["OUTPUT_FOLDER"], f"batch_{uid}")
    os.makedirs(batch_input, exist_ok=True)

    for f in files:
        if f.filename and allowed(f.filename):
            f.save(os.path.join(batch_input, secure_filename(f.filename)))

    results = batch_process(
        batch_input, batch_output,
        pipeline=pipeline,
        diy_mode=diy_mode,                                     # NEW
        pixel_width=pixel_width,
        num_colors=num_colors,
        cell_size=cell_size,
        palette_name=palette,
    )

    zip_path = os.path.join(app.config["OUTPUT_FOLDER"], f"batch_{uid}.zip")
    with zipfile.ZipFile(zip_path, "w") as zf:
        for root, dirs, fnames in os.walk(batch_output):
            for fn in fnames:
                full    = os.path.join(root, fn)
                arcname = os.path.relpath(full, batch_output)
                zf.write(full, arcname)

    return jsonify({
        "success": True,
        "uid": uid,
        "processed": len(results),
        "download_url": f"/download/batch_{uid}.zip",
        "results": results,
    })


@app.route("/api/palettes")
def get_palettes():
    info = {}
    for name, colors in COLOR_SCHEMES.items():
        if colors:
            info[name] = {"count": len(colors),
                          "preview": ["#%02x%02x%02x" % c for c in colors[:8]]}
        else:
            info[name] = {"count": "adaptive", "preview": []}
    return jsonify(info)


# ── file serving ─────────────────────────────────────────────────────────────

@app.route("/output/auto/<filename>")
def serve_auto(filename):
    return send_file(os.path.join(app.config["OUTPUT_FOLDER"], "auto", filename))

@app.route("/output/diy/<filename>")
def serve_diy(filename):
    return send_file(os.path.join(app.config["OUTPUT_FOLDER"], "diy", filename))

@app.route("/download/<filename>")
def download(filename):
    return send_file(os.path.join(app.config["OUTPUT_FOLDER"], filename), as_attachment=True)

@app.route("/api/download_pair/<uid>/<stem>")
def download_pair(uid, stem):
    auto_path = os.path.join(app.config["OUTPUT_FOLDER"], "auto", f"{uid}_{stem}_auto.png")
    diy_path  = os.path.join(app.config["OUTPUT_FOLDER"], "diy",  f"{uid}_{stem}_diy.png")
    leg_path  = os.path.join(app.config["OUTPUT_FOLDER"], "diy",  f"{uid}_{stem}_diy_legend.png")

    zip_path  = os.path.join(app.config["OUTPUT_FOLDER"], f"{uid}_{stem}_pair.zip")
    with zipfile.ZipFile(zip_path, "w") as zf:
        if os.path.exists(auto_path): zf.write(auto_path, f"{stem}_auto_fill.png")
        if os.path.exists(diy_path):  zf.write(diy_path,  f"{stem}_diy_kit.png")
        if os.path.exists(leg_path):  zf.write(leg_path,  f"{stem}_diy_legend.png")

    return send_file(zip_path, as_attachment=True,
                     download_name=f"{stem}_pixelcraft_pair.zip")


if __name__ == "__main__":
    port  = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_ENV") == "development"
    print(f"\n🎨 PixelCraft Studio — http://0.0.0.0:{port}\n")
    app.run(debug=debug, host="0.0.0.0", port=port)
