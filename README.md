# Document Hub

A clean, self-hosted web application for browsing, searching, and opening your local documents. Built with Flask and designed for students and professionals who want quick access to their study materials from any browser on their local network.

## Features

- **Bird's-eye view** of all your documents organized by category — folders are auto-discovered from the `study/` directory
- **Full-text search** across PDF, PPTX, DOCX, and TXT files — find documents by filename or by content inside them
- **Thumbnail previews** generated automatically for every document
- **One-click open** — files open in your system's default application (LibreOffice, Evince, etc.)
- **Folder filtering** with a clean navigation bar to jump between subjects
- **Responsive design** that works on desktop, tablet, and mobile browsers
- **No database required** — reads directly from your filesystem, so adding files is as simple as dropping them in a folder
- **Fully dynamic** — add or remove subject folders inside `study/` and they appear automatically on refresh

## Tech Stack

- **Backend:** Python 3, Flask
- **Document parsing:** python-pptx, python-docx, PyMuPDF (fitz)
- **Thumbnail generation:** Pillow (PIL), PyMuPDF
- **Frontend:** Vanilla HTML/CSS/JS, Font Awesome icons

## Quick Start

```bash
# Clone the repository
git clone https://github.com/yourusername/document-hub.git
cd document-hub

# Create virtual environment and install dependencies
python3 -m venv venv
source venv/bin/activate
pip install flask python-pptx python-docx pymupdf pillow

# Add your documents to subject folders inside study/
mkdir -p study/chemistry study/math study/english
# Then copy your PDFs, PPTXs, DOCXs into the respective folders

# Run the app
python app.py
```

Then open `http://127.0.0.1:5000` in your browser.

## Folder Structure

```
document-hub/
├── app.py                  # Main Flask application
├── templates/
│   └── index.html          # Frontend template
├── static/
│   └── css/
│       └── style.css       # Stylesheet
├── uploads/
│   └── thumbnails/         # Auto-generated thumbnails (created on first run)
├── study/                  # <-- All your documents go here
│   ├── chemistry/          # Drop Chemistry files here
│   ├── math/               # Drop Math files here
│   ├── english/            # Drop English files here
│   └── ...                 # Add any folders you want — they appear automatically
└── venv/
```

## Adding New Categories

Simply create a new folder inside `study/` and add files to it. The app auto-discovers all subdirectories on every page load and refresh — no configuration needed.

```bash
mkdir study/physics
cp ~/Downloads/*.pdf study/physics/
# Refresh the browser — Physics tab appears automatically
```

## Supported File Types

| Format | Thumbnail | Full-Text Search | Open in App |
|--------|-----------|------------------|-------------|
| PDF    | Yes       | Yes              | Yes         |
| PPTX   | Yes*      | Yes              | Yes         |
| DOCX   | Yes*      | Yes              | Yes         |
| TXT    | Placeholder| Yes             | Yes         |

\*PPTX and DOCX thumbnails use embedded document previews when available, otherwise generate a styled placeholder with the file extension.

## Screenshots

*(Add your own screenshots here)*

## License

MIT
