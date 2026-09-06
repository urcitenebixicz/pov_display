"""Convert a square image into precomputed serial data for the POV display.

The output is angle-major RGB data: image[angle][led][color].  Expensive
polar-sector averaging is done here so the Arduino only performs lookups.
"""
import argparse

import json
import math
from pathlib import Path

from PIL import Image
from PIL import ImageDraw


DEFAULT_LEDS_PER_SIDE = 21
DEFAULT_PITCH_MM = 6.0
DEFAULT_INNER_RADIUS_MM = 1.5
DEFAULT_MIN_SAMPLES = 8
DEFAULT_ANGLE_SLOTS = 360
DEFAULT_PREFIX = "image_linear"
DEFAULT_INPUT = Path(__file__).parent / "vzor2.png"


def parse_args():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("input", type=Path, nargs="?", default=DEFAULT_INPUT, help="source image")
	parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent)
	parser.add_argument("--prefix", default=DEFAULT_PREFIX)
	parser.add_argument("--leds-per-side", type=int, default=DEFAULT_LEDS_PER_SIDE)
	parser.add_argument("--pitch-mm", type=float, default=DEFAULT_PITCH_MM)
	parser.add_argument("--inner-radius-mm", type=float, default=DEFAULT_INNER_RADIUS_MM)
	parser.add_argument("--min-samples", type=int, default=DEFAULT_MIN_SAMPLES)
	parser.add_argument("--angle-slots", type=int, default=DEFAULT_ANGLE_SLOTS)
	parser.add_argument("--rotation-degrees", type=float, default=0.0)
	parser.add_argument("--clockwise", action="store_true")
	return parser.parse_args()


def validate_args(args):
	if args.leds_per_side <= 0:
		raise ValueError("leds-per-side must be positive")
	if args.pitch_mm <= 0 or args.inner_radius_mm <= 0:
		raise ValueError("pitch-mm and inner-radius-mm must be positive")
	if args.min_samples <= 0 or args.angle_slots <= 0:
		raise ValueError("min-samples and angle-slots must be positive")
	if args.angle_slots % args.min_samples != 0:
		raise ValueError("angle-slots must be divisible by min-samples")
	if not args.prefix or Path(args.prefix).name != args.prefix:
		raise ValueError("prefix must be a simple file name without a directory")


def source_pixel(image, x, y):
	width, height = image.size
	x = min(width - 1, max(0, int(round(x))))
	y = min(height - 1, max(0, int(round(y))))
	return image.getpixel((x, y))


def sample_sector(image, center, inner_radius, outer_radius, start_angle, end_angle):
	"""Average source pixels inside one annular angular sector."""
	width, height = image.size
	cx, cy = center
	pixels = []
	min_x = max(0, math.floor(cx - outer_radius))
	max_x = min(width - 1, math.ceil(cx + outer_radius))  // dgfdhdhf
	min_y = max(0, math.floor(cy - outer_radius))
	max_y = min(height - 1, math.ceil(cy + outer_radius))

	for y in range(min_y, max_y + 1):
		for x in range(min_x, max_x + 1):
			dx = x - cx
			dy = y - cy
			radius = math.hypot(dx, dy)
			if radius < inner_radius or radius >= outer_radius:
				continue
			angle = math.atan2(dy, dx) % (2 * math.pi)
			if start_angle <= angle < end_angle:
				pixels.append(image.getpixel((x, y)))

	if not pixels:
		angle = (start_angle + end_angle) / 2
		radius = (inner_radius + outer_radius) / 2
		return source_pixel(image, cx + radius * math.cos(angle), cy + radius * math.sin(angle))

	count = len(pixels)
	return tuple(sum(pixel[channel] for pixel in pixels) // count for channel in range(3))


def led_radii_mm(leds_per_side, pitch_mm, inner_radius_mm):
	left = [inner_radius_mm + index * pitch_mm for index in range(leds_per_side)]
	right = [inner_radius_mm + pitch_mm / 2 + index * pitch_mm for index in range(leds_per_side)]
	return list(reversed(left)) + right


def sample_count(radius_mm, pitch_mm, min_samples):
	return max(min_samples, round(2 * math.pi * radius_mm / pitch_mm))


def led_intervals(radii_mm, pitch_mm, pixel_scale):
	half_pitch = pitch_mm / 2
	return [
		(max(0.0, radius - half_pitch) * pixel_scale,
		 (radius + half_pitch) * pixel_scale)
		for radius in radii_mm
	]


def sector_polygon(center, inner_radius, outer_radius, start_angle, end_angle, size):
	"""Return a drawable polygon for an annular sector, including its center."""
	cx, cy = center
	point_count = max(2, int(math.ceil((end_angle - start_angle) * outer_radius / 2)))
	outer_points = [
		(cx + outer_radius * math.cos(start_angle + step * (end_angle - start_angle) / point_count),
		 cy + outer_radius * math.sin(start_angle + step * (end_angle - start_angle) / point_count))
		for step in range(point_count + 1)
	]
	if inner_radius == 0:
		points = [(cx, cy)] + outer_points
	else:
		inner_points = [
			(cx + inner_radius * math.cos(start_angle + step * (end_angle - start_angle) / point_count),
			 cy + inner_radius * math.sin(start_angle + step * (end_angle - start_angle) / point_count))
			for step in range(point_count, -1, -1)
		]
		points = outer_points + inner_points
	return [(round(x), round(y)) for x, y in points if 0 <= x < size and 0 <= y < size]


def render_polar_preview(rows, led_intervals, image_size, rotation_degrees, clockwise):
	preview_size = max(256, image_size)
	center = ((preview_size - 1) / 2, (preview_size - 1) / 2)
	scale = (preview_size / 2) / (image_size / 2)
	preview = Image.new("RGB", (preview_size, preview_size), "black")
	draw = ImageDraw.Draw(preview)
	direction = -1 if clockwise else 1
	for angle_index, row in enumerate(rows):
		if direction > 0:
			start_degrees = angle_index + rotation_degrees
		else:
			start_degrees = -(angle_index + 1) + rotation_degrees
		start_angle = math.radians(start_degrees)
		end_angle = start_angle + math.radians(1) * direction
		if direction < 0:
			start_angle, end_angle = end_angle, start_angle
		for led_index, pixel in enumerate(row):
			polygon = sector_polygon(
				center,
				led_intervals[led_index][0] * scale,
				led_intervals[led_index][1] * scale,
				start_angle,
				end_angle,
				preview_size,
			)
			if len(polygon) >= 3:
				draw.polygon(polygon, fill=pixel)
	return preview


def convert(args):
	validate_args(args)
	with Image.open(args.input) as source:
		size = min(source.width, source.height)
		left = (source.width - size) // 2
		top = (source.height - size) // 2
		image = source.crop((left, top, left + size, top + size)).convert("RGB")

	angles = args.angle_slots
	center = ((image.width - 1) / 2, (image.height - 1) / 2)
	radii_mm = led_radii_mm(args.leds_per_side, args.pitch_mm, args.inner_radius_mm)
	led_samples = [sample_count(radius, args.pitch_mm, args.min_samples) for radius in radii_mm]
	outer_radius_mm = max(radii_mm) + args.pitch_mm / 2
	pixel_scale = (min(image.size) / 2) / outer_radius_mm
	radii = [radius * pixel_scale for radius in radii_mm]
	intervals = led_intervals(radii_mm, args.pitch_mm, pixel_scale)

	rows = []
	for angle_index in range(angles):
		direction = -1 if args.clockwise else 1
		if direction > 0:
			sector_start_degrees = angle_index + args.rotation_degrees
		else:
			sector_start_degrees = -(angle_index + 1) + args.rotation_degrees
		sector_start = math.radians(sector_start_degrees) % (2 * math.pi)
		sector_end = sector_start + math.radians(1)
		if sector_end <= 2 * math.pi:
			ranges = [(sector_start, sector_end)]
		else:
			ranges = [(sector_start, 2 * math.pi), (0, sector_end - 2 * math.pi)]
		row = []
		for led_index in range(len(radii)):
			sample_angle_index = (angle_index * led_samples[led_index]) // angles
			sample_start_degrees = sample_angle_index * 360 / led_samples[led_index] + args.rotation_degrees
			sample_start = math.radians(sample_start_degrees) % (2 * math.pi)
			sample_end = sample_start + math.radians(360 / led_samples[led_index])
			if sample_end <= 2 * math.pi:
				sample_ranges = [(sample_start, sample_end)]
			else:
				sample_ranges = [(sample_start, 2 * math.pi), (0, sample_end - 2 * math.pi)]
			samples = [sample_sector(image, center, intervals[led_index][0], intervals[led_index][1], start, end)
					   for start, end in sample_ranges]
			row.append(tuple(sum(sample[channel] for sample in samples) // len(samples) for channel in range(3)))
		rows.append(row)

	args.output_dir.mkdir(parents=True, exist_ok=True)
	data_path = args.output_dir / f"{args.prefix}.dat"
	preview_path = args.output_dir / f"{args.prefix}_preview.png"
	grid_preview_path = args.output_dir / f"{args.prefix}_grid.png"
	metadata_path = args.output_dir / f"{args.prefix}.json"

	with data_path.open("wb") as output:
		for row in rows:
			for red, green, blue in row:
				output.write(bytes((red, green, blue)))

	preview = render_polar_preview(
		rows,
		intervals,
		image.width,
		args.rotation_degrees,
		args.clockwise,
	)
	preview.save(preview_path)

	grid_preview = Image.new("RGB", (len(radii), angles))
	for y, row in enumerate(rows):
		for x, pixel in enumerate(row):
			grid_preview.putpixel((x, y), pixel)
	grid_preview.save(grid_preview_path)

	metadata = {
		"angles": angles,
		"leds": len(radii),
		"angle_slots": angles,
		"pitch_mm": args.pitch_mm,
		"inner_radius_mm": args.inner_radius_mm,
		"radii_mm": radii_mm,
		"samples_per_led": led_samples,
		"rotation_degrees": args.rotation_degrees,
		"clockwise": args.clockwise,
		"payload_bytes": angles * len(radii) * 3,
		"data_file": data_path.name,
	}
	metadata_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
	print(f"Saved {data_path} ({metadata['payload_bytes']} bytes)")
	print(f"Saved {preview_path} (polar preview)")
	print(f"Saved {grid_preview_path} ({len(radii)} x {angles} data grid)")
	print(f"Saved {metadata_path}")


if __name__ == "__main__":
	try:
		convert(parse_args())
	except (FileNotFoundError, OSError, ValueError) as error:
		raise SystemExit(str(error)) from error
