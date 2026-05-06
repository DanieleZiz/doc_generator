# BeeOps Document Generator

Universal pipeline for generating professional LaTeX-based PDFs from Markdown files.

## Prerequisites
- **Python 3.10+**
- **Pandoc**
- **MiKTeX** (or any LaTeX distribution)

## Setup
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Usage
Run the production script:
```powershell
python scripts/produce.py <path_to_md_or_dir> --mode <chapter|book>
```

The generator assumes the target document directory contains:
- `templates/` (for LaTeX templates)
- `images/` (for logos and assets)
- `products/` (output destination)
