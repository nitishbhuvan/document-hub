import os
import subprocess
import zipfile
from flask import (Flask, render_template, request, send_from_directory,
                   jsonify, url_for, send_file, Response)
from pptx import Presentation
from docx import Document
from PIL import Image, ImageDraw, ImageFont
import fitz  # PyMuPDF
from pathlib import Path
from converter import convert_to_pdf, get_conversion_status, is_converted

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STUDY_DIR = os.path.join(BASE_DIR, "study")
THUMBNAIL_DIR = os.path.join(BASE_DIR, "uploads", "thumbnails")

os.makedirs(THUMBNAIL_DIR, exist_ok=True)
os.makedirs(STUDY_DIR, exist_ok=True)

SUPPORTED_EXTENSIONS = {'.pdf', '.pptx', '.docx', '.txt', '.xlsx', '.ppt', '.doc'}

FOLDER_COLORS = [
    "#e74c3c", "#3498db", "#f39c12", "#2ecc71",
    "#9b59b6", "#e67e22", "#1abc9c", "#e91e63",
    "#00bcd4", "#ff5722", "#607d8b", "#795548",
]

EXT_COLORS = {
    "PDF": "#e74c3c", "PPTX": "#d35400", "DOCX": "#2980b9",
    "XLSX": "#27ae60", "TXT": "#7f8c8d", "PPT": "#d35400", "DOC": "#2980b9",
}
DEFAULT_EXT_COLOR = "#34495e"


def get_top_level_folders():
    """Return sorted list of top-level folder names inside study/."""
    if not os.path.exists(STUDY_DIR):
        return []
    folders = []
    for name in sorted(os.listdir(STUDY_DIR)):
        if os.path.isdir(os.path.join(STUDY_DIR, name)) and not name.startswith('.'):
            folders.append(name)
    return folders


def get_folder_color(folder_name):
    """Assign a consistent color to each top-level folder."""
    folders = get_top_level_folders()
    try:
        idx = folders.index(folder_name)
        return FOLDER_COLORS[idx % len(FOLDER_COLORS)]
    except ValueError:
        return FOLDER_COLORS[0]


def walk_study_dir():
    """
    Recursively walk study/ and return a tree structure.

    Returns:
        dict: { top_folder: { subfolder_rel_path: [file_info, ...], ... }, ... }
              subfolder_rel_path is '' for files directly in the top folder,
              or 'IA1', 'IA2', 'unit-1/notes' for nested subfolders.
    """
    tree = {}
    if not os.path.exists(STUDY_DIR):
        return tree

    for top_folder in sorted(os.listdir(STUDY_DIR)):
        top_path = os.path.join(STUDY_DIR, top_folder)
        if not os.path.isdir(top_path) or top_folder.startswith('.'):
            continue

        tree[top_folder] = {}

        for dirpath, dirnames, filenames in os.walk(top_path):
            # Skip hidden dirs
            dirnames[:] = [d for d in dirnames if not d.startswith('.')]

            # Get relative path from top_folder
            rel = os.path.relpath(dirpath, top_path)
            if rel == '.':
                rel_key = ''
            else:
                rel_key = rel.replace(os.sep, '/')

            if rel_key not in tree[top_folder]:
                tree[top_folder][rel_key] = []

            for filename in sorted(filenames):
                if filename.startswith('.'):
                    continue
                full_path = os.path.join(dirpath, filename)
                ext = Path(filename).suffix.lower()
                if ext not in SUPPORTED_EXTENSIONS:
                    continue
                tree[top_folder][rel_key].append({
                    "name": filename,
                    "folder": top_folder,
                    "subfolder": rel_key,       # '' if directly in top folder
                    "path": full_path,
                    "ext": ext[1:].upper(),
                    "size": os.path.getsize(full_path),
                })

            # Remove empty subfolder keys (folders with no supported files)
            if not tree[top_folder][rel_key]:
                del tree[top_folder][rel_key]

    return tree


def generate_placeholder_thumb(file_path):
    p = Path(file_path)
    ext = p.suffix[1:].upper()
    thumb_name = f"placeholder_{p.stem}_{ext}.png"
    thumb_path = os.path.join(THUMBNAIL_DIR, thumb_name)

    if os.path.exists(thumb_path):
        return thumb_name

    color = EXT_COLORS.get(ext, DEFAULT_EXT_COLOR)
    img = Image.new("RGB", (200, 260), color)
    draw = ImageDraw.Draw(img)

    try:
        font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
    except Exception:
        font_big = ImageFont.load_default()
        font_small = font_big

    bbox = draw.textbbox((0, 0), ext, font=font_big)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text(((200 - tw) / 2, (260 - th) / 2 - 30), ext, fill="white", font=font_big)

    name = p.stem[:20] + "..." if len(p.stem) > 20 else p.stem
    bbox2 = draw.textbbox((0, 0), name, font=font_small)
    tw2 = bbox2[2] - bbox2[0]
    draw.text(((200 - tw2) / 2, (260 - th) / 2 + 40), name, fill="#ecf0f1", font=font_small)

    img.save(thumb_path)
    return thumb_name


def get_thumbnail(file_path):
    p = Path(file_path)
    ext = p.suffix.lower()
    real_thumb_name = f"{p.stem}_{ext[1:]}_real.png"
    real_thumb_path = os.path.join(THUMBNAIL_DIR, real_thumb_name)

    placeholder_name = f"placeholder_{p.stem}_{ext[1:].upper()}.png"
    placeholder_path = os.path.join(THUMBNAIL_DIR, placeholder_name)

    try:
        if ext == ".pdf":
            if os.path.exists(real_thumb_path):
                return real_thumb_name
            doc = fitz.open(file_path)
            page = doc.load_page(0)
            pix = page.get_pixmap(dpi=100)
            pix.save(real_thumb_path)
            doc.close()
            return real_thumb_name

        elif ext in [".pptx", ".docx"]:
            if os.path.exists(real_thumb_path):
                return real_thumb_name
            with zipfile.ZipFile(file_path, 'r') as z:
                for zp in ['docProps/thumbnail.jpeg', 'docProps/thumbnail.jpg', 'docProps/thumbnail.png']:
                    if zp in z.namelist():
                        with z.open(zp) as tf:
                            with open(real_thumb_path, 'wb') as f:
                                f.write(tf.read())
                        return real_thumb_name
    except Exception as e:
        print(f"Error generating thumbnail for {file_path}: {e}")

    if os.path.exists(placeholder_path):
        return placeholder_name
    return generate_placeholder_thumb(file_path)


def extract_text(file_path):
    ext = Path(file_path).suffix.lower()
    text = ""
    try:
        if ext == ".pptx":
            prs = Presentation(file_path)
            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text += shape.text + " "
                    if shape.has_table:
                        for row in shape.table.rows:
                            for cell in row.cells:
                                text += cell.text + " "
        elif ext == ".docx":
            doc = Document(file_path)
            for para in doc.paragraphs:
                text += para.text + " "
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text += cell.text + " "
        elif ext == ".pdf":
            doc = fitz.open(file_path)
            for page in doc:
                text += page.get_text()
            doc.close()
        elif ext == ".txt":
            with open(file_path, 'r', errors='ignore') as f:
                text = f.read()
    except Exception as e:
        print(f"Error extracting text from {file_path}: {e}")
    return text.lower()


import time

@app.route('/')
def index():
    tree = walk_study_dir()
    top_folders = sorted(tree.keys())
    folder_colors = {f: get_folder_color(f) for f in top_folders}
    folder_totals = {}
    for tf, subs in tree.items():
        folder_totals[tf] = sum(len(files) for files in subs.values())
    return render_template('index.html', tree=tree, top_folders=top_folders,
                           folder_colors=folder_colors, folder_totals=folder_totals,
                           cache_bust=int(time.time()))


@app.route('/search')
def search():
    query = request.args.get('q', '').lower().strip()
    if not query:
        return jsonify([])

    results = []
    tree = walk_study_dir()

    for top_folder, subfolders in tree.items():
        for subfolder, files in subfolders.items():
            for file in files:
                match = False
                match_type = ""

                if query in file["name"].lower():
                    match = True
                    match_type = "filename"
                else:
                    content = extract_text(file["path"])
                    if query in content:
                        match = True
                        match_type = "content"

                if match:
                    results.append({
                        "name": file["name"],
                        "folder": top_folder,
                        "subfolder": subfolder,
                        "path": file["path"],
                        "ext": file["ext"],
                        "size": file["size"],
                        "match_type": match_type,
                    })

    return jsonify(results)


@app.route('/open')
def open_file():
    path = request.args.get('path')
    if path and os.path.exists(path):
        try:
            subprocess.Popen(['xdg-open', path],
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
            return jsonify({"status": "ok"})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500
    return jsonify({"status": "error", "message": "File not found"}), 404


@app.route('/thumbnail/<path:filename>')
def serve_thumbnail(filename):
    return send_from_directory(THUMBNAIL_DIR, filename)


@app.route('/thumb_for_path')
def thumb_for_path():
    path = request.args.get('path', '')
    if path and os.path.exists(path):
        thumb_name = get_thumbnail(path)
        if thumb_name:
            return jsonify({"url": url_for('serve_thumbnail', filename=thumb_name)})
    return jsonify({"url": None})


# ===== Conversion & Viewing Routes =====

@app.route('/api/poweroff', methods=['POST'])
def api_poweroff():
    """Power off the hosting PC."""
    data = request.get_json(force=True, silent=True) or {}
    if data.get('password') != 'aninit':
        return jsonify({"status": "error", "message": "Unauthorized"}), 403
    
    try:
        # Command for Ubuntu/Linux to power off
        subprocess.Popen(['poweroff'])
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/convert', methods=['POST'])
def api_convert():
    """Convert a file to PDF. Returns status immediately, conversion runs async."""
    data = request.get_json(force=True)
    path = data.get('path', '')
    if not path or not os.path.exists(path):
        return jsonify({"status": "error", "message": "File not found"}), 404

    result = convert_to_pdf(path)
    return jsonify(result)


@app.route('/api/convert_status')
def api_convert_status():
    """Check conversion status without triggering conversion."""
    path = request.args.get('path', '')
    if not path or not os.path.exists(path):
        return jsonify({"status": "error", "message": "File not found"}), 404

    result = get_conversion_status(path)
    return jsonify(result)


@app.route('/view')
def view_file():
    """Serve a converted PDF for in-browser viewing."""
    path = request.args.get('path', '')
    if not path or not os.path.exists(path):
        return "File not found", 404

    # If it's not a PDF, check for converted version
    p = Path(path)
    if p.suffix.lower() != '.pdf':
        cached = get_converted_path(path)
        if cached and os.path.exists(cached):
            path = cached
        else:
            return jsonify({"status": "not_ready",
                           "message": "File not yet converted. Call /api/convert first."}), 202

    # Security: ensure the file is within our study or converted directory
    real_path = os.path.realpath(path)
    allowed_dirs = [os.path.realpath(STUDY_DIR), os.path.realpath(os.path.join(BASE_DIR, 'uploads', 'converted'))]
    if not any(real_path.startswith(d) for d in allowed_dirs):
        return "Access denied", 403

    directory = os.path.dirname(path)
    filename = os.path.basename(path)
    return send_file(path, mimetype='application/pdf', as_attachment=False)


if __name__ == '__main__':
    tree = walk_study_dir()
    total_files = sum(len(f) for sf in tree.values() for f in sf.values())
    print(f"Document Hub - Found {len(tree)} folders, {total_files} files")
    print("Starting server on http://127.0.0.1:5000")
    app.run(host='0.0.0.0', port=5000, debug=True)
