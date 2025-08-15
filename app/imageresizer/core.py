from __future__ import annotations

import io
from typing import Optional, Tuple, Literal

from PIL import Image, ImageOps


ResizeMode = Literal["scale", "contain", "cover"]
OutputFormat = Literal["original", "jpeg", "png", "webp"]


def parse_hex_color(hex_string: str) -> Tuple[int, int, int, int]:
	"""Parse a CSS-like hex color string (e.g., #RRGGBB or #RRGGBBAA) into RGBA tuple.

	Raises ValueError for invalid input.
	"""
	s = hex_string.strip().lstrip("#")
	if len(s) == 6:
		r = int(s[0:2], 16)
		g = int(s[2:4], 16)
		b = int(s[4:6], 16)
		return (r, g, b, 255)
	elif len(s) == 8:
		r = int(s[0:2], 16)
		g = int(s[2:4], 16)
		b = int(s[4:6], 16)
		a = int(s[6:8], 16)
		return (r, g, b, a)
	else:
		raise ValueError(f"Invalid hex color: {hex_string}")


def _compute_scaled_dimensions(
	original_width: int,
	original_height: int,
	target_width: Optional[int],
	target_height: Optional[int],
	mode: ResizeMode,
) -> Tuple[int, int]:
	"""Compute resized dimensions for the given mode.

	- scale: if both w and h provided, use them exactly; if only one provided, scale proportionally
	- contain: require both w and h; scale down/up to fit within box, preserving aspect ratio
	- cover: require both w and h; scale to fill the box, preserving aspect ratio, cropping may be needed later
	"""
	ow, oh = original_width, original_height
	if mode == "scale":
		if target_width and target_height:
			return int(target_width), int(target_height)
		elif target_width and not target_height:
			ratio = target_width / ow
			return int(round(ow * ratio)), int(round(oh * ratio))
		elif target_height and not target_width:
			ratio = target_height / oh
			return int(round(ow * ratio)), int(round(oh * ratio))
		else:
			return ow, oh

	if not (target_width and target_height):
		raise ValueError(f"Mode '{mode}' requires both width and height")

	w, h = float(target_width), float(target_height)
	ratio_w = w / ow
	ratio_h = h / oh
	if mode == "contain":
		ratio = min(ratio_w, ratio_h)
	elif mode == "cover":
		ratio = max(ratio_w, ratio_h)
	else:
		raise ValueError(f"Unknown mode: {mode}")

	new_w = max(1, int(round(ow * ratio)))
	new_h = max(1, int(round(oh * ratio)))
	return new_w, new_h


def _ensure_mode(mode: str) -> ResizeMode:
	m = mode.lower().strip()
	if m not in ("scale", "contain", "cover"):
		raise ValueError("mode must be one of: scale, contain, cover")
	return m  # type: ignore[return-value]


def _ensure_format(fmt: str) -> OutputFormat:
	f = fmt.lower().strip()
	if f not in ("original", "jpeg", "png", "webp"):
		raise ValueError("format must be one of: original, jpeg, png, webp")
	return f  # type: ignore[return-value]


def _flatten_if_needed(img: Image.Image, background_rgba: Tuple[int, int, int, int]) -> Image.Image:
	"""Flatten image to remove alpha using the given background color."""
	if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
		background = Image.new("RGBA", img.size, background_rgba)
		background.paste(img, mask=img.split()[-1])
		return background.convert("RGB")
	return img


def _central_crop(img: Image.Image, target_width: int, target_height: int) -> Image.Image:
	width, height = img.size
	left = max(0, (width - target_width) // 2)
	top = max(0, (height - target_height) // 2)
	right = min(width, left + target_width)
	bottom = min(height, top + target_height)
	return img.crop((left, top, right, bottom))


def resize_image_bytes(
	input_bytes: bytes,
	target_width: Optional[int] = None,
	target_height: Optional[int] = None,
	mode: ResizeMode = "contain",
	pad_to_size: bool = True,
	background_color: Tuple[int, int, int, int] = (0, 0, 0, 0),
	output_format: OutputFormat = "original",
	quality: int = 85,
) -> Tuple[bytes, str]:
	"""Resize an image and return bytes and MIME type string.

	- mode:
	  - scale: exact size if both dims provided; proportional if one dim
	  - contain: fit inside box; if pad_to_size True, letterbox to exact size
	  - cover: fill the box, cropping overflow
	- background_color: RGBA used for padding or flattening JPEG
	- output_format: original keeps input format (except palette/alpha for JPEG)
	"""
	with Image.open(io.BytesIO(input_bytes)) as image:
		image = ImageOps.exif_transpose(image)
		original_format = (image.format or "PNG").lower()
		original_width, original_height = image.size

		resize_mode = _ensure_mode(mode)
		final_format = _ensure_format(output_format)
		if final_format == "original":
			final_format = {
				"jpg": "jpeg",
				"jpeg": "jpeg",
				"png": "png",
				"webp": "webp",
			}.get(original_format, "png")

		new_w, new_h = _compute_scaled_dimensions(
			original_width, original_height, target_width, target_height, resize_mode
		)

		resized = image.convert("RGBA").resize((new_w, new_h), resample=Image.Resampling.LANCZOS)

		if resize_mode == "cover" and target_width and target_height:
			resized = _central_crop(resized, int(target_width), int(target_height))
		elif resize_mode == "contain" and pad_to_size and target_width and target_height:
			canvas = Image.new("RGBA", (int(target_width), int(target_height)), background_color)
			x = (canvas.width - resized.width) // 2
			y = (canvas.height - resized.height) // 2
			canvas.paste(resized, (x, y), resized)
			resized = canvas

		buffer = io.BytesIO()

		mime = "image/png"
		if final_format == "jpeg":
			# JPEG does not support alpha
			output_image = _flatten_if_needed(resized, background_color).convert("RGB")
			output_image.save(buffer, format="JPEG", quality=max(1, min(95, int(quality))), optimize=True, progressive=True)
			mime = "image/jpeg"
		elif final_format == "png":
			resized.save(buffer, format="PNG", optimize=True)
			mime = "image/png"
		elif final_format == "webp":
			lossless = False if resized.mode == "RGB" else True
			resized.save(buffer, format="WEBP", quality=max(1, min(100, int(quality))), lossless=lossless, method=6)
			mime = "image/webp"
		else:
			# Fallback to PNG
			resized.save(buffer, format="PNG", optimize=True)
			mime = "image/png"

		return buffer.getvalue(), mime