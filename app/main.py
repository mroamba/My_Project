from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse, Response, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.imageresizer.core import resize_image_bytes, parse_hex_color


app = FastAPI(title="Image Resizer", version="1.0.0")

static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(static_dir), html=True), name="static")


@app.get("/api/health")
async def health() -> JSONResponse:
	return JSONResponse({"status": "ok"})


@app.get("/")
async def index() -> RedirectResponse:
	return RedirectResponse(url="/static/index.html", status_code=307)


@app.post("/api/resize")
async def resize_endpoint(
	file: UploadFile = File(...),
	width: Optional[int] = Form(None),
	height: Optional[int] = Form(None),
	mode: str = Form("contain"),
	pad: bool = Form(True),
	background: str = Form("#00000000"),
	format: str = Form("original"),
	quality: int = Form(85),
) -> Response:
	try:
		file_bytes = await file.read()
		bg_rgba = parse_hex_color(background)
		output_bytes, mime = resize_image_bytes(
			input_bytes=file_bytes,
			target_width=width,
			target_height=height,
			mode=mode, pad_to_size=pad,
			background_color=bg_rgba,
			output_format=format, quality=quality,
		)
		filename_root = Path(file.filename or "image").stem
		ext_map = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
		ext = ext_map.get(mime, "png")
		disposition = f"attachment; filename=\"{filename_root}_resized.{ext}\""
		return Response(content=output_bytes, media_type=mime, headers={"Content-Disposition": disposition})
	except ValueError as ve:
		raise HTTPException(status_code=400, detail=str(ve))
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to resize image: {exc}")