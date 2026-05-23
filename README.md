# Document Hub

A clean, self-hosted web application for browsing, searching, and opening your local documents. Built with Flask and designed for students and professionals who want quick access to their study materials from any browser on their local network.

## Features

- **Bird's-eye view** of all your documents organized by category (Chemistry, Python Programming, Electrical Engineering, Health Foundation, Math, Indian Constitution, English)
- **Full-text search** across PDF, PPTX, DOCX, and TXT files — find documents by filename or by content inside them
- **Thumbnail previews** generated automatically for every document
- **One-click open** — files open in your system's default application (LibreOffice, Evince, etc.)
- **Folder filtering** with a clean navigation bar to jump between subjects
- **Responsive design** that works on desktop, tablet, and mobile browsers
- **No database required** — reads directly from your filesystem, so adding files is as simple as dropping them in a folder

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

# Add your documents to the category folders
# (chemistry/, math/, english/, etc.)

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
│   └── thumbnails/         # Auto-generated thumbnails
├── chemistry/              # Drop your Chemistry files here
├── python-programming/     # Drop your Python files here
├── electrical-engineerring/
├── health-foundation/
├── math/
├── indian-constitution/
├── english/
└── venv/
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
