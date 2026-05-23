import os
import subprocess
import zipfile
from flask import Flask, render_template, request, send_from_directory, jsonify, url_for
from pptx import Presentation
from docx import Document
from pptx.util import Inches, Emu
from PIL import Image, ImageDraw, ImageFont
import fitz  # PyMuPDF
from pathlib import Path

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FOLDERS = [
    "chemistry", "python-programming", "electrical-engineerring",
    "health-foundation", "math", "indian-constitution", "english"
]
THUMBNAIL_DIR = os.path.join(BASE_DIR, "uploads", "thumbnails")
STATIC_DIR = os.path.join(BASE_DIR, "static")

os.makedirs(THUMBNAIL_DIR, exist_ok=True)

# Color scheme for each folder
FOLDER_COLORS = {
    "chemistry": "#e74c3c",
    "python-programming": "#3498db",
    "electrical-engineerring": "#f39c12",
    "health-foundation": "#2ecc71",
    "math": "#9b59b6",
    "indian-constitution": "#e67e22",
    "english": "#1abc9c",
}

# File type colors
EXT_COLORS = {
    "PDF": "#e74c3c",
    "PPTX": "#d35400",
    "DOCX": "#2980b9",
    "XLSX": "#27ae60",
    "TXT": "#7f8c8d",
}
DEFAULT_EXT_COLOR = "#34495e"


def generate_placeholder_thumb(file_path):
    """Generate a placeholder thumbnail with file extension text."""
    p = Path(file_path)
    ext = p.suffix[1:].upper()
    thumb_name = f"placeholder_{p.stem}_{ext}.png"
    thumb_path = os.path.join(THUMBNAIL_DIR, thumb_name)

    if os.path.exists(thumb_path):
        return thumb_name

    color = EXT_COLORS.get(ext, DEFAULT_EXT_COLOR)
    img = Image.new("RGB", (200, 260), color)
    draw = ImageDraw.Draw(img)

    # Draw extension text
    try:
        font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
    except Exception:
        font_big = ImageFont.load_default()
        font_small = font_big

    # Center the extension text
    bbox = draw.textbbox((0, 0), ext, font=font_big)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text(((200 - tw) / 2, (260 - th) / 2 - 30), ext, fill="white", font=font_big)

    # Draw filename (truncated)
    name = p.stem[:20] + "..." if len(p.stem) > 20 else p.stem
    bbox2 = draw.textbbox((0, 0), name, font=font_small)
    tw2 = bbox2[2] - bbox2[0]
    draw.text(((200 - tw2) / 2, (260 - th) / 2 + 40), name, fill="#ecf0f1", font=font_small)

    img.save(thumb_path)
    return thumb_name


def get_thumbnail(file_path):
    """Try to extract a real thumbnail; fall back to a generated placeholder."""
    p = Path(file_path)
    ext = p.suffix.lower()
    real_thumb_name = f"{p.stem}_{ext[1:]}_real.png"
    real_thumb_path = os.path.join(THUMBNAIL_DIR, real_thumb_name)

    # If we already generated a placeholder, return it immediately (fast)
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
            # Try to extract embedded thumbnail from zip
            if os.path.exists(real_thumb_path):
                return real_thumb_name
            with zipfile.ZipFile(file_path, 'r') as z:
                for thumb_zip_path in ['docProps/thumbnail.jpeg', 'docProps/thumbnail.jpg', 'docProps/thumbnail.png']:
                    if thumb_zip_path in z.namelist():
                        with z.open(thumb_zip_path) as thumb_file:
                            with open(real_thumb_path, 'wb') as f:
                                f.write(thumb_file.read())
                        return real_thumb_name

    except Exception as e:
        print(f"Error generating thumbnail for {file_path}: {e}")

    # Fallback: generate a placeholder
    if os.path.exists(placeholder_path):
        return placeholder_name
    return generate_placeholder_thumb(file_path)


def extract_text(file_path):
    """Extract searchable text from pptx, docx, pdf, and txt files."""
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


def build_file_index():
    """Scan all folders and build the file index."""
    all_files = {}
    for folder in FOLDERS:
        folder_path = os.path.join(BASE_DIR, folder)
        if not os.path.exists(folder_path):
            all_files[folder] = []
            continue

        files = []
        for filename in sorted(os.listdir(folder_path)):
            if filename.startswith('.'):
                continue
            full_path = os.path.join(folder_path, filename)
            if os.path.isfile(full_path):
                files.append({
                    "name": filename,
                    "folder": folder,
                    "path": full_path,
                    "ext": Path(filename).suffix[1:].upper(),
                    "size": os.path.getsize(full_path),
                })
        all_files[folder] = files
    return all_files


@app.route('/')
def index():
    file_index = build_file_index()
    folder_colors = FOLDER_COLORS
    return render_template('index.html', folders=FOLDERS, file_index=file_index,
                           folder_colors=folder_colors)


@app.route('/search')
def search():
    query = request.args.get('q', '').lower().strip()
    if not query:
        return jsonify([])

    results = []
    for folder in FOLDERS:
        folder_path = os.path.join(BASE_DIR, folder)
        if not os.path.exists(folder_path):
            continue

        for filename in sorted(os.listdir(folder_path)):
            if filename.startswith('.'):
                continue
            full_path = os.path.join(folder_path, filename)
            if not os.path.isfile(full_path):
                continue

            match = False
            match_type = ""

            # Match by filename
            if query in filename.lower():
                match = True
                match_type = "filename"
            else:
                # Match by content
                content = extract_text(full_path)
                if query in content:
                    match = True
                    match_type = "content"

            if match:
                results.append({
                    "name": filename,
                    "folder": folder,
                    "path": full_path,
                    "ext": Path(filename).suffix[1:].upper(),
                    "size": os.path.getsize(full_path),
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


if __name__ == '__main__':
    print("Starting Document Hub on http://127.0.0.1:5000")
    app.run(debug=True, host='127.0.0.1', port=5000)
