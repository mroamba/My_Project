#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from app.imageresizer.core import resize_image_bytes, parse_hex_color


def main() -> None:
	parser = argparse.ArgumentParser(description="Resize images from the command line")
	parser.add_argument("input", type=Path, help="Input image path")
	parser.add_argument("--width", type=int, default=None)
	parser.add_argument("--height", type=int, default=None)
	parser.add_argument("--mode", choices=["scale", "contain", "cover"], default="contain")
	parser.add_argument("--no-pad", action="store_true", help="Do not pad to exact size for contain mode")
	parser.add_argument("--background", default="#00000000", help="Background hex (RRGGBB[AA])")
	parser.add_argument("--format", choices=["original", "jpeg", "png", "webp"], default="original")
	parser.add_argument("--quality", type=int, default=85)
	parser.add_argument("--output", "-o", type=Path, help="Output file path (inferred if omitted)")

	args = parser.parse_args()

	input_bytes = args.input.read_bytes()
	bg = parse_hex_color(args.background)
	out_bytes, mime = resize_image_bytes(
		input_bytes,
		target_width=args.width,
		target_height=args.height,
		mode=args.mode,
		pad_to_size=(not args.no_pad),
		background_color=bg,
		output_format=args.format,
		quality=args.quality,
	)

	ext_map = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
	if args.output:
		output_path = args.output
	else:
		stem = args.input.stem
		ext = ext_map.get(mime, "png")
		output_path = args.input.with_name(f"{stem}_resized.{ext}")

	output_path.write_bytes(out_bytes)
	print(f"Saved {output_path} ({mime}, {len(out_bytes)/1024:.1f} KB)")


if __name__ == "__main__":
	main()