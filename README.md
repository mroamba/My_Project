# Image Resizer

A simple image resizer with a FastAPI web UI and a CLI, built with Pillow.

## Run the web server

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000` and upload an image.

## CLI usage

```bash
python cli.py path/to/image.jpg --width 800 --height 600 --mode contain --format webp --quality 85
```

This will save alongside the input as `*_resized.webp`. Use `--output` to set a custom output path.
