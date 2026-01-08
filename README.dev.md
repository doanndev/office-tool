# Quickstart (dev)

1. Create a virtualenv:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the app:

```bash
uvicorn app.main:app --reload
```

Notes: For PDF features requiring system libs (qpdf, poppler, libreoffice) install them via your OS package manager (brew/apt) when needed. The initial merge implementation uses PyPDF2 (pure Python) so it works without external system deps.
